from pathlib import Path

from app.core.response import ApiException

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_AUDIO_BYTES = 10 * 1024 * 1024  # 10 MB

_IMAGE_RULES: dict[str, tuple[set[str], tuple[bytes, ...]]] = {
    ".png": ({"image/png"}, (b"\x89PNG\r\n\x1a\n",)),
    ".jpg": ({"image/jpeg", "image/jpg"}, (b"\xff\xd8\xff",)),
    ".jpeg": ({"image/jpeg", "image/jpg"}, (b"\xff\xd8\xff",)),
    ".webp": ({"image/webp"}, (b"RIFF",)),
}

_AUDIO_RULES: dict[str, tuple[set[str], tuple[bytes, ...]]] = {
    ".wav": ({"audio/wav", "audio/x-wav", "audio/wave"}, (b"RIFF",)),
    ".mp3": ({"audio/mpeg", "audio/mp3"}, (b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2")),
    ".webm": ({"audio/webm", "video/webm"}, (b"\x1a\x45\xdf\xa3",)),
    ".m4a": ({"audio/mp4", "audio/x-m4a", "audio/m4a"}, (b"ftyp",)),
}


def _has_valid_magic(data: bytes, magic_prefixes: tuple[bytes, ...], ext: str) -> bool:
    """校验文件二进制魔数头，防止伪造扩展名上传。"""
    if ext == ".webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    if ext == ".wav":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WAVE"
    if ext == ".m4a":
        return len(data) >= 12 and data[4:8] == b"ftyp"
    return any(data.startswith(prefix) for prefix in magic_prefixes)


def validate_uploaded_media(
    filename: str | None,
    content_type: str | None,
    data: bytes,
    media_kind: str,
) -> str:
    """
    执行上传文件三重安全校验：扩展名白名单 + MIME 校验 + 文件头魔数校验。
    :param filename: 原始文件名
    :param content_type: HTTP Content-Type
    :param data: 读取的文件字节流
    :param media_kind: "image" 或 "audio"
    :return: 规范化后的安全扩展名（如 ".png"）
    """
    if not filename:
        raise ApiException("缺少文件名", code=4001, status_code=400)
    ext = Path(filename).suffix.lower()

    rules = _IMAGE_RULES if media_kind == "image" else _AUDIO_RULES
    max_size = MAX_IMAGE_BYTES if media_kind == "image" else MAX_AUDIO_BYTES
    label = "图片" if media_kind == "image" else "音频"

    if ext not in rules:
        raise ApiException(
            f"不支持的{label}格式 {ext}，仅支持: {', '.join(sorted(rules))}",
            code=4002,
            status_code=400,
        )
    if not data:
        raise ApiException(f"上传的{label}文件为空", code=4003, status_code=400)
    if len(data) > max_size:
        raise ApiException(
            f"{label}体积超出限制（最大 {max_size // (1024 * 1024)}MB）",
            code=4004,
            status_code=400,
        )

    allowed_mimes, magic_prefixes = rules[ext]
    normalized_mime = (content_type or "").split(";")[0].strip().lower()
    if normalized_mime and normalized_mime not in allowed_mimes:
        raise ApiException(
            f"{label} MIME 类型不匹配: {normalized_mime}", code=4005, status_code=400
        )

    if not _has_valid_magic(data, magic_prefixes, ext):
        raise ApiException(
            f"{label}文件内容与扩展名 {ext} 不符，已拦截", code=4006, status_code=400
        )

    return ext
