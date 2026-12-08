"""Portable desktop and instrument artwork vocabulary, independent of hosts."""
PROFILE = 'desktop-instruments-v1'
# These are appearance parts. Semantic controls compose them without DSP or OS logic.
CHROME = (
    'window', 'button', 'launcher', 'title_close', 'title_minimize', 'title_maximize',
    'title_restore', 'resize_grip', 'desktop', 'taskbar', 'dock', 'menu_bar',
    'menu_item', 'menu_separator', 'tooltip', 'dialog', 'panel', 'group',
    'toolbar', 'statusbar', 'tab', 'tab_panel', 'list', 'list_item', 'tree_expander',
    'table_header', 'table_cell', 'selection', 'focus_ring', 'text_field',
    'text_area', 'caret', 'pointer', 'scrollbar_track', 'scrollbar_thumb',
    'scrollbar_arrow', 'splitter', 'checkbox', 'radio', 'toggle', 'progress',
)
INSTRUMENTS = (
    'numeric_field', 'stepper', 'knob', 'dial_pointer', 'slider_track', 'slider_thumb',
    'dropdown', 'segmented_choice', 'detent', 'trigger_pad', 'readout', 'segment',
    'meter_track', 'meter_fill', 'meter_peak', 'gauge', 'gauge_pointer', 'lamp',
    'socket', 'plug', 'image_frame', 'legend_swatch', 'plot_frame', 'annotation',
)
STATES = ('normal', 'hover', 'pressed', 'focused', 'disabled', 'selected', 'checked',
          'unavailable', 'active', 'inactive', 'connected', 'disconnected')


def require_complete(families, states):
    """Refuse incomplete full-profile packs; partial legacy profiles stay explicit."""
    from .model import SkinPackError
    for family, names in (('chrome', CHROME), ('instrument', INSTRUMENTS)):
        missing = set(names) - set(families.get(family, {}))
        if missing:
            raise SkinPackError(f'{PROFILE} missing {family}: {sorted(missing)}')
    for family in ('chrome', 'instrument'):
        if set(STATES) - set((states or {}).get(family, {})):
            raise SkinPackError(f'{PROFILE} requires all states for {family}')
