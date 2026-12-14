# Общие элементы пресетов.
def banner(g, x, y, text, color):
    g.text(x, y, text, 72, color, weight=900, anchor='mm',
           stroke_w=10, stroke_color='rgba(0,0,0,0.8)')
