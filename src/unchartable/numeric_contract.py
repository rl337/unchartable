"""Exact edit proposals; floats are used only for display geometry."""
from decimal import Decimal, InvalidOperation, ROUND_FLOOR, localcontext


def numeric_proposal(value, minimum, maximum, step='1', origin=None):
    """Snap to decimal ticks, ties upward; preserve explicit off-grid endpoints.

    Returns value (geometry float), exact (decimal string), tick (integer string
    or None at an off-grid endpoint), and endpoint (minimum/maximum or None).
    Hosts remain authoritative; this function never changes their model.

    >>> numeric_proposal('0.30000000000000004', 0, 1, '0.1')['exact']
    '0.3'
    """
    try: v,lo,hi,s,o=map(lambda x:Decimal(str(x)),(value,minimum,maximum,step,minimum if origin is None else origin))
    except InvalidOperation as exc:raise ValueError('Invalid decimal proposal') from exc
    if any(len(str(x))>256 or x.is_finite() and abs(x.as_tuple().exponent)>100 for x in (v,lo,hi,s,o)):raise ValueError('Decimal precision exceeds limit')
    if not all(x.is_finite() for x in (v,lo,hi,s,o)) or lo>=hi or s<=0:
        raise ValueError('Invalid proposal domain/step')
    with localcontext() as context:
        context.prec=1024
        endpoint='minimum' if v<=lo else 'maximum' if v>=hi else None
        tick=((v-o)/s+Decimal('.5')).to_integral_value(rounding=ROUND_FLOOR)
        result=lo if endpoint=='minimum' else hi if endpoint=='maximum' else max(lo,min(hi,o+tick*s))
        if result==lo:endpoint='minimum'
        if result==hi:endpoint='maximum'
        grid=(result-o)/s
        exact=format(result,'f').rstrip('0').rstrip('.') if '.' in format(result,'f') else format(result,'f')
        return dict(value=float(result),exact='0' if result==0 else exact,
                    tick=str(int(grid)) if grid==grid.to_integral_value() else None,endpoint=endpoint)
