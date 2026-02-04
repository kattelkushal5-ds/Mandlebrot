# 1. Create the README file with the content
cat <<EOF > README.md
# 🌀 3D Mandelbrot Relief Explorer

A high-performance, interactive 3D visualization tool for exploring the Mandelbrot set. This application renders the fractal as a 3D relief map where the "height" of the terrain is determined by the escape time of the complex coordinates.

## ✨ Features
* **3D Relief Rendering:** Uses PyVista to turn the 2D fractal into a dynamic 3D landscape.
* **Interactive 2D Zoom:** A dedicated 2D selection mode using Matplotlib for precise region selection.
* **Real-time Controls:** Adjust resolution, iteration depth, and height scaling on the fly.
* **Quick Locations:** One-click teleportation to Seahorse Valley and Elephant Valley.

## 🚀 Installation
\`\`\`bash
pip install numpy pyvista pyvistaqt matplotlib PyQt5
\`\`\`

## 🎮 How to Use
Run the script:
\`\`\`bash
python mandlebrot.py
\`\`\`
* **Left Click + Drag:** Rotate the 3D landscape.
* **Scroll Wheel:** Zoom the camera.
* **2D Zoom Mode:** Click the button, draw a rectangle on the 2D popup, and close it to update the 3D view.
EOF

# 2. Add all files to Git
git add mandlebrot.py README.md

# 3. Create the commit
git commit -m "Initial commit: Add Mandelbrot script and README"

# 4. Push to GitHub
git push -u origin main