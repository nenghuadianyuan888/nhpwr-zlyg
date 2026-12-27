# -*- coding: utf-8 -*-
"""内联 SVG 线性图标（24×24，currentColor 描边），全站离线可用。"""

def _svg(body):
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + body + '</svg>')

ICONS = {
    'bolt': _svg('<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>'),
    'flask': _svg('<path d="M9 3h6M10 3v6l-5 8a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-8V3"/><path d="M7.5 15h9"/>'),
    'factory': _svg('<path d="M3 21h18M4 21V10l5 3V9l5 3V5h6v16"/><path d="M8 21v-4M12 21v-4M17 21v-4"/>'),
    'pulse': _svg('<path d="M2 12h4l2-7 4 14 2-7h8"/>'),
    'layers': _svg('<path d="M12 2 2 7l10 5 10-5-10-5Z"/><path d="m2 12 10 5 10-5M2 17l10 5 10-5"/>'),
    'shield': _svg('<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>'),
    'check': _svg('<circle cx="12" cy="12" r="10"/><path d="m8 12 3 3 5-6"/>'),
    'check-simple': _svg('<path d="m5 12 5 5L20 7"/>'),
    'arrow': _svg('<path d="M5 12h14M13 6l6 6-6 6"/>'),
    'chev-down': _svg('<path d="m6 9 6 6 6-6"/>'),
    'phone': _svg('<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 2 .7 2.9a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.2-1.2a2 2 0 0 1 2.1-.5c.9.3 1.9.6 2.9.7a2 2 0 0 1 1.7 2Z"/>'),
    'mail': _svg('<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 6-10 7L2 6"/>'),
    'pin': _svg('<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>'),
    'clock': _svg('<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>'),
    'chat': _svg('<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2Z"/><path d="M8 9h8M8 13h5"/>'),
    'wechat': _svg('<path d="M8.5 4C4.9 4 2 6.6 2 9.7c0 1.7.9 3.2 2.3 4.2l-.6 2.1 2.3-1.2c.8.2 1.6.3 2.5.3h.6"/><path d="M15.5 9c3.6 0 6.5 2.3 6.5 5.1 0 1.5-.8 2.8-2.1 3.7l.5 1.9-2.1-1c-.9.3-1.8.5-2.8.5-3.6 0-6.5-2.3-6.5-5.1S11.9 9 15.5 9Z"/><circle cx="6" cy="9" r=".6" fill="currentColor"/><circle cx="10" cy="9" r=".6" fill="currentColor"/><circle cx="13.5" cy="13" r=".6" fill="currentColor"/><circle cx="17.5" cy="13" r=".6" fill="currentColor"/>'),
    'whatsapp': _svg('<path d="M21 11.5a8.5 8.5 0 0 1-12.4 7.5L3 21l2.1-5.5A8.5 8.5 0 1 1 21 11.5Z"/><path d="M8.5 9.5c.3 2.4 2.6 4.7 5 5l1-1.3 1.6.8c-.2 1-1.1 1.6-2.1 1.5-3.3-.3-5.7-2.7-6-6 0-1 .6-1.9 1.6-2.1l.8 1.6Z"/>'),
    'download': _svg('<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>'),
    'doc': _svg('<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/><path d="M14 2v6h6M8 13h8M8 17h8M8 9h2"/>'),
    'wrench': _svg('<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.8 2.8-2.1-2.1 2.8-2.8Z"/>'),
    'headset': _svg('<path d="M4 14v-2a8 8 0 0 1 16 0v2"/><path d="M18 19a2 2 0 0 1-2 2h-2M4 14a2 2 0 0 1 2-2h1v6H6a2 2 0 0 1-2-2Zm16 0a2 2 0 0 0-2-2h-1v6h1a2 2 0 0 0 2-2Z"/>'),
    'calc': _svg('<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M8 6h8M8 11h.01M12 11h.01M16 11h.01M8 15h.01M12 15h.01M16 15h.01M8 19h4M16 19h.01"/>'),
    'book': _svg('<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V2H6.5A2.5 2.5 0 0 0 4 4.5v15Z"/><path d="M4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5"/>'),
    'plane': _svg('<path d="M17.8 19.2 16 11l3.5-3.5a2.1 2.1 0 0 0-3-3L13 8 4.8 6.2a1 1 0 0 0-.8 1.7l6.3 4.3-2.6 2.6-2.2-.5a.8.8 0 0 0-.7 1.3l2.8 2.8 2.8 2.8a.8.8 0 0 0 1.3-.7l-.5-2.2 2.6-2.6 4.3 6.3a1 1 0 0 0 1.7-.8Z"/>'),
    'car': _svg('<path d="M5 17h14M3 13l2-5a2 2 0 0 1 1.9-1.3h10.2A2 2 0 0 1 19 8l2 5v4a1 1 0 0 1-1 1h-1a2 2 0 0 1-4 0H9a2 2 0 0 1-4 0H4a1 1 0 0 1-1-1Z"/><path d="M3 13h18"/>'),
    'chip': _svg('<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/><rect x="9.5" y="9.5" width="5" height="5" rx="1"/>'),
    'medical': _svg('<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M12 8v8M8 12h8"/>'),
    'gear': _svg('<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.9.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.9 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.9l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.9.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.9-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.9V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z"/>'),
    'target': _svg('<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>'),
    'ruler': _svg('<path d="M21.3 8.7 15.3 2.7a1 1 0 0 0-1.4 0L2.7 13.9a1 1 0 0 0 0 1.4l6 6a1 1 0 0 0 1.4 0l11.2-11.2a1 1 0 0 0 0-1.4Z"/><path d="m7.5 10.5 2 2M10.5 7.5l2 2M13.5 4.5l2 2"/>'),
    'globe': _svg('<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10Z"/>'),
    'award': _svg('<circle cx="12" cy="8" r="6"/><path d="M15.5 13 17 22l-5-3-5 3 1.5-9"/>'),
    'users': _svg('<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>'),
    'play': _svg('<circle cx="12" cy="12" r="10"/><polygon points="10 8 16 12 10 16 10 8"/>'),
    'thermo': _svg('<path d="M14 14.8V4a2 2 0 0 0-4 0v10.8a4 4 0 1 0 4 0Z"/>'),
    'drop': _svg('<path d="M12 2.7 5.6 9.1a9 9 0 1 0 12.8 0Z"/>'),
    'flame': _svg('<path d="M12 22c4.4 0 7-2.8 7-6.5 0-2.7-1.6-4.7-3.2-6.4C14.4 7.6 13 5.6 13 3c-3 2-5 4.6-5 7 0-1.2-.5-2.3-1.4-3.2C5 8.6 5 10.7 5 13c0 4.4 2.6 9 7 9Z"/>'),
    'home': _svg('<path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1Z"/>'),
    'hand': _svg('<path d="M11 13V5a1.5 1.5 0 0 1 3 0v6M14 11V4.5a1.5 1.5 0 0 1 3 0V12M17 11.5v-2a1.5 1.5 0 0 1 3 0V15a7 7 0 0 1-7 7h-1.5a6 6 0 0 1-4.8-2.4L4 15.2a1.5 1.5 0 0 1 2.4-1.8L9 16"/>'),
    'spark': _svg('<path d="M12 2v4M12 18v4M2 12h4M18 12h4M4.9 4.9l2.8 2.8M16.3 16.3l2.8 2.8M4.9 19.1l2.8-2.8M16.3 7.7l2.8-2.8"/><circle cx="12" cy="12" r="3"/>'),
    'chart': _svg('<path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 5-6"/>'),
    'refresh': _svg('<path d="M3 12a9 9 0 0 1 15.5-6.3L21 8M21 3v5h-5M21 12a9 9 0 0 1-15.5 6.3L3 16M3 21v-5h5"/>'),
}


def icon(name, cls='ico'):
    svg = ICONS.get(name, ICONS['check'])
    return svg.replace('<svg ', f'<svg class="{cls}" ', 1)