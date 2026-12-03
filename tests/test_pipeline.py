from room2move.pipeline import InventoryPipeline
from room2move.volume.estimate import VolumeModel


def test_pipeline_from_array(stub_detector, blank_image):
    pipe = InventoryPipeline(detector=stub_detector, volume_model=VolumeModel())
    inv = pipe.from_image_array(blank_image)
    assert inv.item_count == 3
    assert stub_detector.calls == 1


def test_pipeline_preprocess_toggle(stub_detector, blank_image):
    pipe = InventoryPipeline(detector=stub_detector, preprocess=False)
    inv = pipe.from_image_array(blank_image)
    assert inv.item_count == 3
