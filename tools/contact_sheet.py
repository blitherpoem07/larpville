# Contact sheet of a frames folder with headless Blender + numpy: blender -b --python sheet.py -- <dir> <out.jpg>
import bpy, sys, os, numpy as np
d, out = sys.argv[sys.argv.index("--") + 1:][:2]
d = os.path.abspath(d)
files = sorted(f for f in os.listdir(d) if f.endswith(".jpg"))
W, H, C = 400, 225, 4
rows = (len(files) + C - 1) // C
sheet = np.zeros((rows * H, C * W, 4), dtype=np.float32); sheet[..., 3] = 1
for i, f in enumerate(files):
    im = bpy.data.images.load(os.path.join(d, f)); im.scale(W, H)
    px = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)
    r, c = rows - 1 - i // C, i % C  # Blender rows start at the bottom
    sheet[r * H:(r + 1) * H, c * W:(c + 1) * W] = px
out_im = bpy.data.images.new("sheet", C * W, rows * H)
out_im.pixels = sheet.ravel(); out_im.filepath_raw = os.path.abspath(out); out_im.file_format = "JPEG"; out_im.save()
