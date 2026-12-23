"""Install verified weights once. Inference and planning never fetch models."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
from video_pipeline_cache import sha256

LOCK = Path(__file__).with_name("models.json")
MODELS = json.loads(LOCK.read_text(encoding="utf-8"))
WHISPER = "Systran/faster-whisper-small"
MS = {
    "model": "iic/speech_seaco_paraformer_large_asr_nat-zh-cn-16k-common-vocab8404-pytorch",
    "vad_model": "iic/speech_fsmn_vad_zh-cn-16k-common-pytorch",
    "punc_model": "iic/punc_ct-transformer_cn-en-common-vocab471067-large",
}
REV = "536b0662742c02347bc0e980a01041f333bce120"
CACHE = Path(os.environ.get("XT_MODEL_DIR", Path.home()/".cache/xingtu-video-clipping/models")).expanduser().resolve()


def model_key(*names):
    return hashlib.sha256(json.dumps([MODELS[n] for n in names], sort_keys=True).encode()).hexdigest()[:16]


def candidates(name):
    slug = name.replace("/", "--")
    yield CACHE / slug
    if "XT_MODEL_DIR" in os.environ:
        return
    if name == WHISPER:
        home = Path(os.environ.get("HF_HOME", Path.home()/".cache/huggingface"))
        yield Path(os.environ.get("HF_HUB_CACHE", home/"hub"))/("models--"+slug)/"snapshots"/REV
    else:
        yield Path.home()/".cache/modelscope/models"/slug/"snapshots/master"
        yield Path.home()/".cache/modelscope/hub/models"/name


def verify(path, name):
    for filename, digest in MODELS[name].items():
        p = path / filename
        if not p.is_file() or sha256(p) != digest:
            return filename
    return None


def local(name, download=False):
    failures = []
    for folder in candidates(name):
        if not folder.is_dir():
            continue
        bad = verify(folder, name)
        if not bad:
            return str(folder)
        failures.append(str(folder / bad))
    if not download:
        raise FileNotFoundError(f"模型缺少或校验失败 {name} {failures}。请运行 scripts/setup.py 安装或指定 XT_MODEL_DIR")
    dest = CACHE / name.replace("/", "--")
    print("下载并核对", name, flush=True)
    opts = dict(local_dir=str(dest), allow_patterns=list(MODELS[name]))
    if name == WHISPER:
        from huggingface_hub import snapshot_download
        snapshot_download(repo_id=name, revision=REV, **opts)
    else:
        from modelscope.hub.snapshot_download import snapshot_download
        snapshot_download(model_id=name, revision="master", **opts)
    bad = verify(dest, name)
    if bad:
        raise RuntimeError(f"模型与制作版本不符，停止加载。请从已验证电脑复制 {name} 到 {dest}，差异文件 {bad}")
    return str(dest)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--download", action="store_true")
    args = ap.parse_args()
    for name in MODELS:
        print(name, local(name, args.download), flush=True)
