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

