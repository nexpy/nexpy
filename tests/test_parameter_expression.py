import inspect

import lmfit.models
import pytest
from lmfit import Model, Parameters
from lmfit.models import GaussianModel, VoigtModel
from nexusformat.nexus import NeXusError

from nexpy.gui.fitdialogs import (check_parameter_expression,
                                  set_parameter_expression)


@pytest.mark.parametrize('expr', [
    'Gaussian_1_center',
    '1.0692*Voigt_2_gamma+sqrt(0.8664*Voigt_2_gamma**2+5.5*Voigt_2_sigma**2)',
    '(Voigt_2_amplitude/(max(1e-15, Voigt_2_sigma*sqrt(2*pi))))'
    '*real(wofz((1j*Voigt_2_gamma)/(max(1e-15, Voigt_2_sigma*sqrt(2)))))',
    '-Voigt_2_sigma',
])
def test_check_allowed(expr):
    check_parameter_expression(expr)


def builtin_model_classes():
    return [c for n, c in inspect.getmembers(lmfit.models, inspect.isclass)
            if issubclass(c, Model)
            and n not in ('Model', 'ExpressionModel', 'SplineModel')]


@pytest.mark.parametrize('model_class', builtin_model_classes(),
                         ids=lambda c: c.__name__)
def test_check_allows_builtin_lmfit_expressions(model_class):
    for p in model_class().make_params().values():
        if p.expr:
            check_parameter_expression(p.expr)


@pytest.mark.parametrize('expr', [
    "open('x')",
    "loadtxt('x')",
    "Gaussian_1_center.__class__",
    "__import__('os').system('id')",
    "max(key=abs)",
    "'text'",
    "[1 for i in range(3)]",
    "lambda: 1",
    "Gaussian_1_center +",
])
def test_check_rejected(expr):
    with pytest.raises(NeXusError):
        check_parameter_expression(expr)


@pytest.fixture
def parameters():
    parameters = Parameters()
    parameters += VoigtModel(prefix='Voigt_2_').make_params()
    parameters += GaussianModel(prefix='Gaussian_1_').make_params()
    return parameters


def test_valid_expression(parameters):
    p = parameters['Voigt_2_center']
    value = set_parameter_expression(p, 'Gaussian_1_center')
    assert value == pytest.approx(parameters['Gaussian_1_center'].value)
    assert p.expr == 'Gaussian_1_center'


def test_empty_expression_removes_it(parameters):
    p = parameters['Voigt_2_height']
    assert set_parameter_expression(p, '') is None
    assert p.expr is None


@pytest.mark.parametrize('expr', [
    "open('x')",
    "undefined_name",
    "Gaussian_1_center +",
    "'text'",
])
def test_invalid_expression_is_restored(parameters, expr):
    p = parameters['Voigt_2_center']
    value, vary = p.value, p.vary
    with pytest.raises(NeXusError):
        set_parameter_expression(p, expr)
    assert p.expr is None
    assert p.value == value
    assert p.vary == vary
    rebuilt = Parameters()
    rebuilt += parameters
    assert all(rebuilt[name].value is not None for name in rebuilt)


def test_invalid_expression_keeps_previous_expression(parameters):
    p = parameters['Voigt_2_height']
    previous = p.expr
    with pytest.raises(NeXusError):
        set_parameter_expression(p, "open('x')")
    assert p.expr == previous
    assert p.value is not None
