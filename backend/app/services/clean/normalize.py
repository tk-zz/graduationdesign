import re

_PUNCT = re.compile(r"[\s#【】\[\]（）()「」《》,，。!！?？:：;；\"'“”‘’·\-_/\\|]+")


def normalize_title(title: str) -> str:
    """去掉标点、空格、井号，统一小写。"""
    return _PUNCT.sub("", title or "").lower()


def bigrams(text: str) -> set[str]:
    text = normalize_title(text)
    if not text:
        return set()
    if len(text) < 2:
        return {text}
    return {text[i : i + 2] for i in range(len(text) - 1)}


def similarity(a: str, b: str) -> float:
    """字符二元组 Jaccard，用于标题聚类与匹配。"""
    ba, bb = bigrams(a), bigrams(b)
    if not ba or not bb:
        return 0.0
    return len(ba & bb) / len(ba | bb)


def extract_keywords(title: str) -> list[str]:
    parts = [
        p
        for p in re.split(
            r"[\s/|｜,，、。!！?？#【】\[\]（）()：:；;\"'“”‘’·—\-~～《》{}\\]+",
            title or "",
        )
        if len(p) >= 2
    ]
    return parts[:5] or ([title] if title else [])
