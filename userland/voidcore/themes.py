"""Theme data can be consumed by desktop, future mobile shells or tests."""
THEMES = [
    dict(name='VOID BLACK', background='#080a0f', surface='#131b27', text='#f3f7ff', muted='#a9bbd0', accent='#67b7ff', glow='#35ddf7'),
    dict(name='CYBERPUNK', background='#100914', surface='#22172a', text='#fff3fc', muted='#ceb4ce', accent='#f6ce65', glow='#fd7eb9'),
    dict(name='GHOST', background='#101316', surface='#242a30', text='#f7fafc', muted='#b9c6d0', accent='#b0e8f5', glow='#81c5ff'),
    dict(name='MATRIX', background='#07100b', surface='#13231a', text='#effff4', muted='#b0c8b8', accent='#78f7a3', glow='#56d996'),
    dict(name='PHANTOM', background='#0d0916', surface='#21182d', text='#f9f2ff', muted='#c5b3d3', accent='#c5a0ff', glow='#ff8bd2'),
    dict(name='NEON BLUE', background='#080a10', surface='#142236', text='#f1f7ff', muted='#a4c0db', accent='#79baff', glow='#68e9ff'),
    dict(name='CRIMSON', background='#12090c', surface='#2c171e', text='#fff3f4', muted='#d4b7bc', accent='#ff8c9d', glow='#ffbc9f'),
    dict(name='ARCTIC', background='#f2f7fc', surface='#ffffff', text='#132638', muted='#465f75', accent='#005d97', glow='#006577'),
    dict(name='OBSIDIAN', background='#0b0c0d', surface='#202225', text='#f4f5f7', muted='#b9bec7', accent='#d2d9e6', glow='#9bdce9'),
    dict(name='QUANTUM', background='#080e14', surface='#12232e', text='#f0fcff', muted='#aac4cf', accent='#68e6e0', glow='#9eaeff')
]
PROFILES = {
    'Ultra Visual': dict(animations=True, blur=True, interval_ms=750),
    'Balanced': dict(animations=True, blur=True, interval_ms=1000),
    'Performance': dict(animations=False, blur=False, interval_ms=2000),
    'Reduced Motion': dict(animations=False, blur=True, interval_ms=1000),
    'Low Graphics': dict(animations=False, blur=False, interval_ms=3000)
}
