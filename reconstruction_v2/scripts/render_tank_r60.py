"""Nine comparison views; rendered scenes must never be saved."""
from render_tank_r59 import run as render

def run(tag):
    return render(tag,folder_name='tank_r60',context_extra=[('context_feedback',(-1.8,-.65,1.40),(0,.03,.89),.95)])
