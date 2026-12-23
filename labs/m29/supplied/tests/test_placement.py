from placement import can_place

NODE_A = {"hostname": "gpu-host-01", "free_gpus": 4}
NODE_B = {"hostname": "gpu-host-02", "free_gpus": 0}


def test_fits_on_one_node():
    assert can_place([NODE_A, NODE_B], 2) is True


def test_not_enough_gpus_anywhere():
    assert can_place([NODE_B], 2) is False
