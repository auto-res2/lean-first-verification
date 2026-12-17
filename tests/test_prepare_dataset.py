import hashlib

from lean_first_verification import npz
from lean_first_verification.observation import run


def test_npz_in_the_sanity_run_gives_the_rows_in_the_declared_order(tmp_path):
    dataset = {"name": "mnist", "path": str(tmp_path / "data" / "mnist.npz"), "test_arrays": ["x_test"], "arrays": ["x_train", "y_train", "x_test", "y_test"],
               "sanity": [{"key": "x_train", "shape": [3, 2, 2]}, {"key": "y_train", "shape": [3]}, {"key": "x_test", "shape": [2, 2, 2]}, {"key": "y_test", "shape": [2]}]}
    prepared = run._prepare_dataset(dataset, "sanity")
    arrays = npz.read_arrays(tmp_path / "data" / "mnist.npz")
    assert prepared["kind"] == "arrays"
    assert prepared["path"] == dataset["path"] and prepared["folder"] == str(tmp_path / "data")
    assert prepared["rows"] == [hashlib.sha256(arrays[key][2]).hexdigest() for key in dataset["arrays"]]
    assert [field["name"] for field in prepared["fields"]] == ["x_test", "x_train", "y_test", "y_train"]
