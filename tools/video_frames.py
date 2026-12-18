# Pull still frames from a gameplay recording with headless Blender (no ffmpeg needed).
# blender -b --python frames.py -- <video> <outdir> <sec,sec,...|every:N>
import bpy, sys, os
video, out, spec = sys.argv[sys.argv.index("--") + 1:][:3]
out = os.path.abspath(out)
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
sc.sequence_editor_create()
strip = sc.sequence_editor.strips.new_movie("v", video, 1, 1)
fps = strip.fps if hasattr(strip, "fps") else sc.render.fps
n = strip.frame_final_duration
sc.frame_end = n
print(f"VIDEO {os.path.basename(video)} frames={n} fps={fps:.2f} secs={n/fps:.1f} size={strip.elements[0].orig_width}x{strip.elements[0].orig_height}")
sc.render.resolution_x, sc.render.resolution_y = strip.elements[0].orig_width, strip.elements[0].orig_height
sc.render.resolution_percentage = 75
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format = "JPEG"
times = [i for i in range(0, int(n / fps), int(spec[6:]))] if spec.startswith("every:") else [float(t) for t in spec.split(",")]
for t in times:
    sc.frame_set(1 + int(t * fps))
    sc.render.filepath = os.path.join(out, f"t{t:05.1f}.jpg")
    bpy.ops.render.render(write_still=True)
