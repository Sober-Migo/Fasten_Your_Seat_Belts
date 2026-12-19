"""GPU smoke test: torch must be the CUDA build whenever it is installed.

torch is the optional "gpu" extra -- the web app never imports it -- so this
suite skips cleanly where torch is absent. Wherever torch IS installed (CI,
which syncs --all-extras, or training machines) the CUDA-build assertion
guards the pin, and the device check runs only where an NVIDIA GPU exists.
"""
import unittest

try:
    import torch
except ImportError:  # torch is the optional "gpu" extra
    torch = None

TORCH = torch is not None


@unittest.skipUnless(TORCH, "torch not installed (optional 'gpu' extra absent)")
class TorchCudaBuildTests(unittest.TestCase):
    def test_torch_is_cuda_build(self):
        self.assertIsNotNone(
            torch.version.cuda,
            "torch is installed but is NOT the CUDA build "
            "(torch.version.cuda is None). Install via the gpu extra.",
        )

    def test_cuda_device_available(self):
        if not torch.cuda.is_available():
            self.skipTest("no NVIDIA GPU available")
        self.assertGreaterEqual(torch.cuda.device_count(), 1)


if __name__ == "__main__":
    unittest.main()
