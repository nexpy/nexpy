import pytest
from nexusformat.nexus import NeXusError

from nexpy.gui.fitdialogs import FitTab, check_composite_model

NAMES = {'Gaussian_1': None, 'Linear_2': None}


class StubTab:

    def __init__(self, names):
        self.models = [{'name': name, 'model': f'model {name}'}
                       for name in names]


def eval_model(text, names=('Gaussian_1', 'Linear_2')):
    return FitTab.eval_model(StubTab(names), text)


@pytest.mark.parametrize('text', [
    "models['Gaussian_1']",
    "models['Gaussian_1']+models['Linear_2']",
    "-models['Gaussian_1']*2.5",
    "models['Gaussian_1']**2",
    "convolve(models['Gaussian_1'], models['Linear_2'])*2",
])
def test_composite_model_allowed(text):
    check_composite_model(text, NAMES)


@pytest.mark.parametrize('text', [
    "__import__('os').system('id') and models['Gaussian_1']",
    "models['Gaussian_1'].__class__",
    "models['Other']",
    "open('x')",
    "convolve(model=models['Gaussian_1'], kernel=models['Linear_2'])",
    "(lambda: 1)()",
    "[1 for i in range(3)]",
    "True",
    "models['Gaussian_1'] +",
])
def test_composite_model_rejected(text):
    with pytest.raises(NeXusError):
        check_composite_model(text, NAMES)


def test_eval_model_rejects_payload(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    payload = ("__import__('os').system('id > poc.txt') "
               "and Gaussian_1 or Gaussian_1")
    with pytest.raises(NeXusError):
        eval_model(payload)
    assert not (tmp_path / 'poc.txt').exists()


def test_eval_model_names():
    assert eval_model('Gaussian_1') == 'model Gaussian_1'


def test_eval_model_prefix_names():
    names = ('Gaussian_1', 'Gaussian_10')
    assert eval_model('Gaussian_10', names) == 'model Gaussian_10'
    assert eval_model('Gaussian_1', names) == 'model Gaussian_1'
