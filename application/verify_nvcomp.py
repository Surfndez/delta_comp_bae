import cupy as cp
from nvidia import nvcomp
import numpy as np

# Create a random image as an example (480x640 RGB)
img = cp.random.randint(0, 255, (480, 640, 3), dtype=cp.uint8)

# Select a codec (e.g., LZ4, SNAPPY, ZSTD, GDEFLATE)
codec = nvcomp.Codec(algorithm="lz4")  # or "snappy", "zstd", "gdeflate"

# Compress the image
compressed = codec.encode(img)

print(f"Original size: {img.nbytes} bytes")
print(f"Compressed size: {compressed.nbytes} bytes")

# Decompress
restored = codec.decode(compressed, img.nbytes)
restored_img = cp.ndarray(img.shape, dtype=img.dtype, memptr=restored)

# Verify correctness
if cp.allclose(img, restored_img):
    print("Compression and decompression successful!")
else:
    print("Something went wrong.")