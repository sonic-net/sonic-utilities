import os
import runpy
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_install_requires():
    with mock.patch('setuptools.setup') as setup, mock.patch('pkg_resources.get_distribution'):
        runpy.run_path(os.path.join(ROOT, 'setup.py'))
    assert 'sonic-py-common' in setup.call_args.kwargs['install_requires']
