import pytest


@pytest.fixture
def relay(direct_deploy, direct_vm):
    direct_vm.check_pickling = True
    return direct_deploy("pack_relay.py", sdk_version="v0.2.16")
