"""Vole machine memory module."""

MEMORY_SIZE = 256


def create_memory():
    return [0] * MEMORY_SIZE 

def clean_line(line):
without_comments = line.split(";")[0]
return without_comments.strip()