"""Explicit component paints, separate from opaque palette tokens."""
import re

def validate_paint(value):
    if not isinstance(value,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?',value):
        raise ValueError('Paint must be hex RGB or RGBA')
