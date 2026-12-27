import re
import warnings
from pathlib import Path

from conda import plugins
from conda.base.context import context
from conda.models.environment import Environment
from conda.models.match_spec import MatchSpec
from conda.plugins.types import EnvironmentSpecBase
from grayskull.base.track_packages import solve_pkg_name
from grayskull.strategy.py_toml import get_all_toml_info
from grayskull.strategy.pypi import PYPI_CONFIG
from packaging.markers import Marker, Variable
from packaging.requirements import Requirement

from .exceptions import RepodataWarning, SolverWarning

extras_re = re.compile(r'\[.+\]')
_INVERTED_COMPARISONS = {
    '<': '>',
    '<=': '>=',
    '>': '<',
    '>=': '<=',
    '==': '==',
    '!=': '!=',
    '~=': '~=',
}

class PyProjectTomlSpec(EnvironmentSpecBase):
    def __init__(self, filename: str):
        self.filename = filename

    def can_handle(self) -> bool:
        """Determines if the EnvSpec plugin can read and operate on the environment described by
        the `filename`.

        Returns
        -------
        bool
            True, if the plugin can interpret the file.
        """
        if self.filename is None or not Path(self.filename).exists():
            raise FileNotFoundError
        return Path(self.filename).name == 'pyproject.toml'

    def parse_markers(self, requirement: Requirement, solver: str) -> str | None:
        """Parse environment markers and return the parsed marker as a string.

        Parameters
        ----------
        requirement : Requirement
            The requirement containing environment markers to parse.

        solver : str
            The solver being used.

        Returns
        -------
        str | None
            The parsed Python constraints, an empty string if no Python constraint applies, or
            None if the requirement's environment markers do not match.
        """
        markers = requirement.marker._markers
        python_versions = []
        for marker in markers:
            if isinstance(marker, list):
                raise NotImplementedError('Nested list in marker not supported')
            elif isinstance(marker, tuple):
                lhs, op, rhs = marker
                if isinstance(lhs, Variable):
                    variable = lhs.value
                    comparison = op.value
                    value = rhs.value
                elif isinstance(rhs, Variable):
                    variable = rhs.value
                    comparison = _INVERTED_COMPARISONS[op.value]
                    value = lhs.value
                else:
                    raise NotImplementedError(f'Unsupported marker: {marker}')
                match variable:
                    case 'os_name' | 'platform_machine' | 'platform_release' | \
                            'platform_system' | 'platform_version' | 'sys_platform':
                        if not Marker(
                            f'{variable} {comparison} "{value}"'
                        ).evaluate():
                            return None
                    case 'python_version' | 'python_full_version':
                        if solver != 'rattler':
                            warnings.warn(
                                'Environment marker regarding Python version for requirement '
                                f'"{requirement}" found. These markers are not yet supported '
                                'in all solvers, so this requirement may be installed '
                                'although not required. See https://github.com/conda/conda/is'
                                'sues/16073 for progress of this feature.',
                                category=SolverWarning,
                            )
                        python_versions.append(f'{comparison}{value}')
                    case _:
                        raise NotImplementedError(
                            f'Unsupported environment marker: {variable}'
                        )
            elif marker == 'or':
                raise NotImplementedError('Unsupported "or" in marker.')
            elif marker == 'and':
                pass
        if len(python_versions) == 0:
            return ''
        return f'python{",".join(python_versions)}'

    def parse_requirement(self, requirement_string: str, solver: str) -> MatchSpec | None:
        """Parses a requirement string and returns a MatchSpec object if applicable.

        Parameters
        ----------
        requirement_string : str
            The requirement string to parse.

        solver : str
            The solver being used.

        Returns
        -------
        conda.models.match_spec.MatchSpec | None
            The parsed MatchSpec object, or None if the requirement is not applicable.
        """
        requirement = Requirement(requirement_string)
        if requirement.url:
            raise NotImplementedError(
                f'Direct URL requirements are not supported: {requirement_string}'
            )
        if any(specifier.operator == '===' for specifier in requirement.specifier):
            raise NotImplementedError(
                f'Arbitrary equality specifiers are not supported: {requirement_string}'
            )
        brackets = []
        if str(requirement.specifier) != '':
            brackets.append(f"version='{requirement.specifier}'")
        if requirement.marker:
            markers = self.parse_markers(requirement, solver)
            if markers is None:
                return None
            if markers:
                brackets.append(f'when=[{markers}]')
        # detect extras like "setuptools-scm[toml]"
        if len(requirement.extras) > 0:
            extras = ','.join([e for e in requirement.extras])
            brackets.append(f'extras=[{extras}]')
            warnings.warn(
                f'Extras "{extras}" found for requirement {requirement.name}. Defining and '
                'installing these extras is part of the V3 repodata specification which is '
                'currently in beta.',
                category=RepodataWarning,
            )
        if len(brackets) > 0:
            brackets = f'[{", ".join(brackets)}]'
        else:
            brackets = ''
        conda_requirement_name = solve_pkg_name(requirement.name, PYPI_CONFIG)
        return MatchSpec(f'{conda_requirement_name}{brackets}')

    @property
    def env(self) -> Environment:
        """Express the provided environment file as a conda environment object.

        Returns
        -------
        conda.models.environment.Environment
            the conda environment represented by the file.
        """
        metadata = get_all_toml_info(self.filename)
        requirements = []
        for section in ['host', 'run']:
            requirements += metadata['requirements'][section]
        for extra in metadata['requirements']['extra']:
            requirements += metadata['requirements']['extra'][extra]
        requested_packages = []
        for requirement in requirements:
            if (parsed_requirement := self.parse_requirement(requirement, solver=context.solver)):
                requested_packages.append(parsed_requirement)
        return Environment(
            platform=context.subdir,
            name='pyproject-toml-environment',
            requested_packages=requested_packages,
        )


@plugins.hookimpl
def conda_environment_specifiers():
    yield plugins.types.CondaEnvironmentSpecifier(
        name='pyproject.toml',
        environment_spec=PyProjectTomlSpec,
        default_filenames=('pyproject.toml',),
        description='Configuration file used by packaging tools',
    )
