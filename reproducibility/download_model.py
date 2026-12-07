from hashlib import sha256
from pathlib import Path
from shutil import copyfileobj
from urllib.request import urlopen

from run import MODEL_HASH

root = Path(__file__).resolve().parent / "model"
target = root / "model.safetensors"
temporary = root / "model.download"
revision = "25ad22710617e2fc76ddfe2d28d1dbff885f9c15"
mirrors = [
    f"https://huggingface.co/amazon/chronos-bolt-tiny/resolve/{revision}/model.safetensors",
]
if target.is_file() and sha256(target.read_bytes()).hexdigest() == MODEL_HASH:
    print("Verified pretrained weights already present.")
else:
    for url in mirrors:
        try:
            with urlopen(url, timeout=75) as response, temporary.open("wb") as handle:
                copyfileobj(response, handle)
            if sha256(temporary.read_bytes()).hexdigest() != MODEL_HASH:
                raise ValueError("Unexpected checkpoint SHA-256")
            temporary.replace(target)
            print("Verified", target)
            break
        except (OSError, ValueError) as exc:
            if temporary.exists():
                temporary.unlink()
            print(url, exc)
    else:
        raise SystemExit("Download model.safetensors from the official model card into model/.")
