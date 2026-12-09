import compiler_cpp
import tokenizer_cpp

NUM_PLACEHOLDER = 'N'
STR_PLACEHOLDER = 'S'
CHAR_PLACEHOLDER = 'C'
IDENT_PLACEHOLDER = 'I'

VOCAB_CHAR_START = 100


def encode_tokens(tokens, shared_vocab):
    encoded = []
    for kind, value in tokens:
        if kind == "IDENT":
            encoded.append(IDENT_PLACEHOLDER)
        elif kind == "NUMBER":
            encoded.append(NUM_PLACEHOLDER)
        elif kind == "STRING":
            encoded.append(STR_PLACEHOLDER)
        elif kind == "CHAR":
            encoded.append(CHAR_PLACEHOLDER)
        else:
            key = (kind, value)
            if key not in shared_vocab:
                shared_vocab[key] = chr(VOCAB_CHAR_START + len(shared_vocab))
            encoded.append(shared_vocab[key])
    return encoded


def levenshtein_distance(seq_a, seq_b):
    n, m = len(seq_a), len(seq_b)
    if n == 0:
        return m
    if m == 0:
        return n
    previous_row = list(range(m + 1))
    for i in range(1, n + 1):
        current_row = [i] + [0] * m
        for j in range(1, m + 1):
            cost = 0 if seq_a[i - 1] == seq_b[j - 1] else 1
            current_row[j] = min(
                previous_row[j] + 1,
                current_row[j - 1] + 1,
                previous_row[j - 1] + cost,
            )
        previous_row = current_row
    return previous_row[m]


def levenshtein_similarity(seq_a, seq_b):
    distance = levenshtein_distance(seq_a, seq_b)
    longest = max(len(seq_a), len(seq_b), 1)
    return max(0.0, 1 - distance / longest)


def kgrams(seq, k):
    if len(seq) < k:
        return set()
    return {tuple(seq[i:i + k]) for i in range(len(seq) - k + 1)}


def kgram_similarity(seq_a, seq_b, k=3):
    grams_a = kgrams(seq_a, k)
    grams_b = kgrams(seq_b, k)
    if not grams_a and not grams_b:
        return 1.0
    union = grams_a | grams_b
    if not union:
        return 0.0
    intersection = grams_a & grams_b
    return len(intersection) / len(union)


def compare(text_a, text_b, k=3):
    tokens_a = tokenizer_cpp.tokenize_cpp(text_a)
    tokens_b = tokenizer_cpp.tokenize_cpp(text_b)
    shared_vocab = {}
    seq_a = encode_tokens(tokens_a, shared_vocab)
    seq_b = encode_tokens(tokens_b, shared_vocab)
    lev_sim = levenshtein_similarity(seq_a, seq_b)
    kgram_sim = kgram_similarity(seq_a, seq_b, k)

    logic_pct = (lev_sim * 0.5 + kgram_sim * 0.5) * 100

    asm_res = compiler_cpp.compare_asm(
        text_a, text_b, levenshtein_similarity, kgram_similarity, k=k
    )

    if asm_res["ok"] and asm_res["value"] is not None:
        gcc_percent = asm_res["value"]
        combined_percent = round((logic_pct + gcc_percent) / 2)
    else:
        gcc_percent = None
        combined_percent = round(logic_pct)

    return {
        "percent": combined_percent,
        "gcc_percent": gcc_percent,
        "has_gcc": True,
        "asm_a": asm_res.get("asm_a", ""),
        "asm_b": asm_res.get("asm_b", ""),
        "criteria": [
            {
                "name": "Расстояние Левенштейна",
                "value": round(lev_sim * 100),
                "note": f"{len(seq_a)} токенов в 1-ом файле, {len(seq_b)} — во 2-ом файле",
            },
            {
                "name": f"K-строки (k={k})",
                "value": round(kgram_sim * 100),
                "note": f"Доля совпадающих последовательностей из {k} токенов подряд",
            },
            {
                "name": "Ассемблер (GCC -O2)",
                "value": asm_res["value"],
                "note": asm_res["note"],
            },
        ],
    }
