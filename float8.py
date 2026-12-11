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
    pass


def is_zero(value):
    return value == 0


def split(byte):
    sign = (byte >> SIGN_SHIFT) & 0b1
    exponent = ((byte >> EXPONENT_SHIFT) & EXPONENT_MASK) - EXPONENT_BIAS
    mantissa = byte & MANTISSA_MASK
    return sign, exponent, mantissa


def join(sign, exponent, mantissa):
    stored_exponent = exponent + EXPONENT_BIAS
    return (sign << SIGN_SHIFT) | (stored_exponent << EXPONENT_SHIFT) | mantissa


def normalize(sign, mantissa, exponent):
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
    sign, exponent, mantissa = split(byte)
    value = (mantissa / 16) * (2 ** exponent)
    return -value if sign else value


def format_value(byte):
    value = to_float(byte)
    if is_zero(value):
        return "0"
    return f"{value:g}"
