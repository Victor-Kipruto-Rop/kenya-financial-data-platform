from uuid import NAMESPACE_DNS, uuid5


def transaction_id(seed: int, index: int) -> str:
    return f"SYN-{uuid5(NAMESPACE_DNS, f'{seed}:{index}')}"


def transaction_reference(seed: int, index: int) -> str:
    return f"TXF{seed}{index:012d}"
