"""8-bit floating point module."""

MANTISSA_BITS = 4   
SIGN_SHIFT = 7
EXPONENT_SHIFT = MANTISSA_BITS
EXPONENT_MASK = 0b111
MANTISSA_MASK = (1 << MANTISSA_BITS) - 1
EXPONENT_BIAS = 4
MIN_EXPONENT = -4
MAX_EXPONENT = 3
NORMAL_MANTISSA = 0b1000


class FloatOverflowError(Exception):
     # Üs MAX_EXPONENT'ı aştığında fırlatılan hata
    pass


def is_zero(value):
    # Değerin sıfır olup olmadığını kontrol eder
    return value == 0


def split(byte):
      # 8 bitlik sayıyı parçalarına ayırır: (işaret, gerçek üs, mantisa)
    sign = (byte >> SIGN_SHIFT) & 0b1
    exponent = ((byte >> EXPONENT_SHIFT) & EXPONENT_MASK) - EXPONENT_BIAS
    mantissa = byte & MANTISSA_MASK
    return sign, exponent, mantissa


def join(sign, exponent, mantissa):
    # split'ın tersi: parçaları tekrar 8 bitlik sayıya paketler
    stored_exponent = exponent + EXPONENT_BIAS
    return (sign << SIGN_SHIFT) | (stored_exponent << EXPONENT_SHIFT) | mantissa


def normalize(sign, mantissa, exponent):
     # İşaretsiz mantisa ve üssü normalize edip byte'a çevirir
    if is_zero(mantissa):
        return 0
    while mantissa > MANTISSA_MASK:
        mantissa >>= 1
        exponent += 1
    while mantissa < NORMAL_MANTISSA:
        mantissa <<= 1
        exponent -= 1
    if exponent > MAX_EXPONENT:
        raise FloatOverflowError("FLOAT OVERFLOW")
    if exponent < MIN_EXPONENT:
        return 0
    return join(sign, exponent, mantissa)


def to_float(byte):
    # 8 bitlik gösterimi normal Python float'ına çevirir
    sign, exponent, mantissa = split(byte)
    value = (mantissa / 16) * (2 ** exponent)
    return -value if sign else value


def format_value(byte):
     # Byte'ı okunabilir metne çevirir
    value = to_float(byte)
    if is_zero(value):
        return "0"
    return f"{value:g}"


def add(first, second):
     # İki 8 bitlik sayıyı toplar
    sign_a, exponent_a, mantissa_a = split(first)
    sign_b, exponent_b, mantissa_b = split(second)

    if is_zero(mantissa_a):
        return normalize(sign_b, mantissa_b, exponent_b)
    if is_zero(mantissa_b):
        return normalize(sign_a, mantissa_a, exponent_a)

    exponent = max(exponent_a, exponent_b)
    mantissa_a >>= exponent - exponent_a
    mantissa_b >>= exponent - exponent_b

    total = (-mantissa_a if sign_a else mantissa_a) + (-mantissa_b if sign_b else mantissa_b)
    if is_zero(total):
        return 0
    sign = 1 if total < 0 else 0
    return normalize(sign, abs(total), exponent)
