import numpy as np
import pyvista as pv
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.widgets import RectangleSelector
import sys

# Try to import QtInteractor from pyvistaqt
try:
    from pyvistaqt import QtInteractor
except ImportError:
    print("Error: pyvistaqt not found.")
    print("Please run: pip install pyvistaqt")
    sys.exit(1)

# Try different Qt backends
try:
    from PyQt5 import QtWidgets, QtCore
    from PyQt5.QtCore import Qt
except ImportError:
    try:
        from PyQt6 import QtWidgets, QtCore
        from PyQt6.QtCore import Qt
    except ImportError:
        try:
            from PySide6 import QtWidgets, QtCore
            from PySide6.QtCore import Qt
        except ImportError:
            print("Error: No Qt backend found.")
            print("Please run: pip install PyQt5")
            sys.exit(1)

class MandelbrotPyVista:
    def __init__(self):
        # Mandelbrot parameters
        self.max_iter = 256
        self.resolution = 500
        # View bounds
        self.x_min, self.x_max = -2.5, 1.0
        self.y_min, self.y_max = -1.25, 1.25
        # Height scaling (subtle relief - slightly higher than before)
        self.height_scale = 0.02
        # Zoom history
        self.history = []
        # Color offset for cycling
        self.color_offset = 0

    def calculate_mandelbrot(self):
        """Calculate the Mandelbrot set"""
        x = np.linspace(self.x_min, self.x_max, self.resolution)
        y = np.linspace(self.y_min, self.y_max, self.resolution)
        X, Y = np.meshgrid(x, y)
        C = X + 1j * Y
        Z = np.zeros_like(C, dtype=complex)
        M = np.ones(C.shape, dtype=float) * self.max_iter
        for i in range(self.max_iter):
            mask = np.abs(Z) <= 2
            Z[mask] = Z[mask]**2 + C[mask]
            escaped = (np.abs(Z) > 2) & (M == self.max_iter)
            M[escaped] = i
        # Smooth coloring for escaped points
        mask = M < self.max_iter
        if mask.any():
            M[mask] = M[mask] + 1 - np.log(np.log(np.abs(Z[mask])))/np.log(2)
        return X, Y, M

    def create_surface(self):
        """Create PyVista surface with height"""
        X, Y, M = self.calculate_mandelbrot()

        # Normalize to 0-1
        M_clipped = np.clip(M, 0, self.max_iter)
        M_norm = M_clipped / self.max_iter
        
        # Scale height RELATIVE TO VIEW SIZE to maintain constant appearance
        view_width = self.x_max - self.x_min
        Z = M_norm * self.height_scale * view_width

        # Create structured grid
        grid = pv.StructuredGrid(X, Y, Z)

        # Use Fortran order
        grid['values'] = M_norm.ravel(order='F')

        return grid


class MandelbrotGUI(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.mandel = MandelbrotPyVista()
        self.setWindowTitle('3D Mandelbrot Relief Explorer')
        self.setGeometry(100, 100, 1600, 900)
        # Matplotlib figure for 2D selection
        self.fig_2d = None
        self.ax_2d = None
        self.selector = None
        self.in_2d_mode = False
        # Central widget
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        layout = QtWidgets.QHBoxLayout(central)
        # PyVista plotter
        self.plotter = QtInteractor(self)
        self.plotter.set_background('#000000')
        # Enable all interactions
        self.plotter.enable_trackball_style()
        layout.addWidget(self.plotter.interactor, 3)
        # Control panel
        controls = self.create_controls()
        layout.addWidget(controls, 1)
        # Initial visualization
        self.update_visualization()

    def create_controls(self):
        """Create control panel"""
        panel = QtWidgets.QWidget()
        panel.setStyleSheet("background-color: #1a1a1a; color: white;")
        layout = QtWidgets.QVBoxLayout(panel)
        layout.setSpacing(15)
        # Title
        title = QtWidgets.QLabel("3D Mandelbrot Controls")
        title.setStyleSheet("font-weight: bold; font-size: 16px; color: #4a9eff;")
        layout.addWidget(title)
        # Resolution
        layout.addWidget(self.create_label("Resolution:"))
        self.res_spin = QtWidgets.QSpinBox()
        self.res_spin.setRange(100, 800)
        self.res_spin.setValue(self.mandel.resolution)
        self.res_spin.setSingleStep(50)
        self.style_spinbox(self.res_spin)
        layout.addWidget(self.res_spin)
        # Iterations
        layout.addWidget(self.create_label("Iterations:"))
        self.iter_spin = QtWidgets.QSpinBox()
        self.iter_spin.setRange(50, 2000)
        self.iter_spin.setValue(self.mandel.max_iter)
        self.iter_spin.setSingleStep(50)
        self.style_spinbox(self.iter_spin)
        layout.addWidget(self.iter_spin)
        # Height Scale
        layout.addWidget(self.create_label("Height Scale:"))
        self.height_slider = QtWidgets.QSlider(Qt.Horizontal)
        self.height_slider.setRange(1, 100)
        self.height_slider.setValue(int(self.mandel.height_scale * 100))
        self.height_slider.valueChanged.connect(self.update_height_only)
        self.style_slider(self.height_slider)
        layout.addWidget(self.height_slider)
        self.height_label = QtWidgets.QLabel(f"{self.mandel.height_scale:.3f}")
        self.height_label.setStyleSheet("color: #ff9e4a; font-weight: bold;")
        layout.addWidget(self.height_label)
        # Color offset slider
        layout.addWidget(self.create_label("Color Shift:"))
        self.color_slider = QtWidgets.QSlider(Qt.Horizontal)
        self.color_slider.setRange(0, 255)
        self.color_slider.setValue(self.mandel.color_offset)
        self.color_slider.valueChanged.connect(self.update_colors_only)
        self.style_slider(self.color_slider)
        layout.addWidget(self.color_slider)
        # Separator
        separator = QtWidgets.QFrame()
        separator.setFrameShape(QtWidgets.QFrame.HLine)
        separator.setStyleSheet("background-color: #444444;")
        layout.addWidget(separator)
        # 2D ZOOM MODE BUTTON (Big and prominent)
        zoom_2d_btn = self.create_button("🖱️ 2D ZOOM MODE\n(Click & Drag Selection)", '#1a1a5d', '#2a2a8d', 14)
        zoom_2d_btn.clicked.connect(self.toggle_2d_mode)
        layout.addWidget(zoom_2d_btn)
        # Separator
        layout.addWidget(separator)
        # Interesting locations
        layout.addWidget(self.create_label("Quick Locations:", bold=True))
        seahorse_btn = self.create_button("Seahorse Valley", '#1a5d5d', '#2a7d7d')
        seahorse_btn.clicked.connect(lambda: self.goto_location(-0.75, 0.1, 0.01))
        layout.addWidget(seahorse_btn)
        spiral_btn = self.create_button("Spiral Area", '#5d5d1a', '#7d7d2a')
        spiral_btn.clicked.connect(lambda: self.goto_location(-0.7269, 0.1889, 0.001))
        layout.addWidget(spiral_btn)
        elephant_btn = self.create_button("Elephant Valley", '#1a5d3d', '#2a7d5d')
        elephant_btn.clicked.connect(lambda: self.goto_location(0.3, 0.0, 0.05))
        layout.addWidget(elephant_btn)
        # Main action buttons
        layout.addWidget(separator)
        recalc_btn = self.create_button("RECALCULATE", '#1a4d1a', '#2a6d2a', 14)
        recalc_btn.clicked.connect(self.recalculate)
        layout.addWidget(recalc_btn)
        zoom_out_btn = self.create_button("ZOOM OUT", '#4d4d1a', '#6d6d2a', 14)
        zoom_out_btn.clicked.connect(self.zoom_out)
        layout.addWidget(zoom_out_btn)
        reset_btn = self.create_button("RESET", '#4d1a1a', '#6d2a2a', 14)
        reset_btn.clicked.connect(self.reset)
        layout.addWidget(reset_btn)
        layout.addStretch()
        # Info label
        self.info_label = QtWidgets.QLabel("")
        self.info_label.setWordWrap(True)
        self.info_label.setStyleSheet("color: #aaaaaa; font-size: 10px; font-family: monospace;")
        layout.addWidget(self.info_label)
        return panel

    def create_label(self, text, bold=False):
        """Create styled label"""
        label = QtWidgets.QLabel(text)
        style = "color: white; font-size: 12px;"
        if bold:
            style += " font-weight: bold; color: #4a9eff;"
        label.setStyleSheet(style)
        return label

    def create_button(self, text, color, hover_color, font_size=12):
        """Create styled button"""
        btn = QtWidgets.QPushButton(text)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {color};
                color: white;
                border: none;
                padding: 10px;
                font-size: {font_size}px;
                font-weight: bold;
                border-radius: 5px;
            }}
            QPushButton:hover {{
                background-color: {hover_color};
            }}
        """)
        return btn

    def style_spinbox(self, spinbox):
        """Style spinbox"""
        spinbox.setStyleSheet("""
            QSpinBox {
                background-color: #2a2a2a;
                color: white;
                border: 1px solid #444444;
                padding: 5px;
                border-radius: 3px;
            }
        """)

    def style_slider(self, slider):
        """Style slider"""
        slider.setStyleSheet("""
            QSlider::groove:horizontal {
                background: #2a2a2a;
                height: 8px;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #4a9eff;
                width: 18px;
                margin: -5px 0;
                border-radius: 9px;
            }
        """)

    def toggle_2d_mode(self):
        """Switch to 2D mode for rectangle selection"""
        # Close any existing 2D window first
        if self.fig_2d is not None:
            plt.close(self.fig_2d)
            self.fig_2d = None
            self.in_2d_mode = False
            return
        
        # Enter 2D mode
        self.in_2d_mode = True
        # Calculate current view for 2D display
        X, Y, M = self.mandel.calculate_mandelbrot()
        # Create 2D matplotlib window
        self.fig_2d = plt.figure(figsize=(12, 10))
        self.fig_2d.patch.set_facecolor('#000000')
        self.ax_2d = self.fig_2d.add_subplot(111)
        
        # Create colormap
        colors = []
        for i in range(256):
            t = (i + self.mandel.color_offset) / 256.0
            r = 0.5 + 0.5 * np.sin(2 * np.pi * (t * 4 + 0.0))
            g = 0.5 + 0.5 * np.sin(2 * np.pi * (t * 4 + 0.33))
            b = 0.5 + 0.5 * np.sin(2 * np.pi * (t * 4 + 0.67))
            colors.append([r**0.8, g**0.8, b**0.8])
        cmap = mcolors.ListedColormap(colors)
        
        # Display 2D mandelbrot
        extent = [self.mandel.x_min, self.mandel.x_max, self.mandel.y_min, self.mandel.y_max]
        self.ax_2d.imshow(M, extent=extent, origin='lower', cmap=cmap, interpolation='bilinear')
        self.ax_2d.set_facecolor('#000000')
        self.ax_2d.set_title('2D View - Draw Rectangle to Zoom\nClose window to return to 3D',
                             color='white', fontsize=14, weight='bold')
        self.ax_2d.set_xlabel('Real Axis', color='white')
        self.ax_2d.set_ylabel('Imaginary Axis', color='white')
        self.ax_2d.tick_params(colors='white')
        
        # Add rectangle selector
        self.selector = RectangleSelector(
            self.ax_2d, self.on_select_2d,
            useblit=True,
            button=[1],
            minspanx=5, minspany=5,
            spancoords='pixels',
            interactive=False,
            props=dict(facecolor='none', edgecolor='white', linewidth=2, linestyle='--')
        )
        
        # Connect close event to reset flag
        self.fig_2d.canvas.mpl_connect('close_event', lambda evt: self._on_2d_close())
        
        plt.show(block=False)  # Non-blocking show
    
    def _on_2d_close(self):
        """Handle 2D window close event"""
        self.fig_2d = None
        self.in_2d_mode = False

    def on_select_2d(self, eclick, erelease):
        """Handle rectangle selection in 2D mode"""
        x1, y1 = eclick.xdata, eclick.ydata
        x2, y2 = erelease.xdata, erelease.ydata
        if x1 is None or y1 is None:
            return
        # Save history
        self.mandel.history.append((
            self.mandel.x_min, self.mandel.x_max,
            self.mandel.y_min, self.mandel.y_max,
            self.mandel.max_iter
        ))
        # Update bounds
        self.mandel.x_min = min(x1, x2)
        self.mandel.x_max = max(x1, x2)
        self.mandel.y_min = min(y1, y2)
        self.mandel.y_max = max(y1, y2)
        # Auto-increase iterations for deep zoom
        zoom_factor = 3.5 / (self.mandel.x_max - self.mandel.x_min)
        if zoom_factor > 100:
            self.mandel.max_iter = min(2000, int(256 + np.log10(zoom_factor) * 200))
            self.iter_spin.setValue(self.mandel.max_iter)
        print(f"Zooming to: [{self.mandel.x_min:.8f}, {self.mandel.x_max:.8f}] x [{self.mandel.y_min:.8f}, {self.mandel.y_max:.8f}]")
        # Close 2D window
        if self.fig_2d:
            plt.close(self.fig_2d)
        self.fig_2d = None
        # Update 3D view
        self.recalculate()

    def update_height_only(self):
        """Update only height without recalculating"""
        self.mandel.height_scale = self.height_slider.value() / 100.0
        self.height_label.setText(f"{self.mandel.height_scale:.3f}")
        self.update_visualization(skip_calc=True)

    def update_colors_only(self):
        """Update only colors without recalculating"""
        self.mandel.color_offset = self.color_slider.value()
        self.update_visualization(skip_calc=True)

    def goto_location(self, x, y, size):
        """Go to interesting location"""
        self.mandel.history.append((
            self.mandel.x_min, self.mandel.x_max,
            self.mandel.y_min, self.mandel.y_max,
            self.mandel.max_iter
        ))
        self.mandel.x_min = x - size
        self.mandel.x_max = x + size
        self.mandel.y_min = y - size
        self.mandel.y_max = y + size
        self.mandel.max_iter = 500
        self.iter_spin.setValue(500)
        self.recalculate()

    def recalculate(self):
        """Recalculate with new parameters"""
        self.mandel.resolution = self.res_spin.value()
        self.mandel.max_iter = self.iter_spin.value()
        self.update_visualization()

    def update_visualization(self, skip_calc=False):
        """Update 3D visualization"""
        if not skip_calc:
            self.info_label.setText("Calculating...")
            QtWidgets.QApplication.processEvents()
        self.grid = self.mandel.create_surface()
        # Clear plotter
        self.plotter.clear()
        self.plotter.set_background('#000000')
        # Create matplotlib colormap
        colors = []
        n_colors = 256
        for i in range(n_colors):
            t = (i + self.mandel.color_offset) / n_colors
            r = 0.5 + 0.5 * np.sin(2 * np.pi * (t * 4 + 0.0))
            g = 0.5 + 0.5 * np.sin(2 * np.pi * (t * 4 + 0.33))
            b = 0.5 + 0.5 * np.sin(2 * np.pi * (t * 4 + 0.67))
            colors.append([r**0.8, g**0.8, b**0.8])
        cmap = mcolors.ListedColormap(colors)
        # Add mesh
        self.plotter.add_mesh(
            self.grid,
            scalars='values',
            cmap=cmap,
            show_scalar_bar=False,
            smooth_shading=True,
            lighting=True,
            specular=0.5,
            specular_power=15
        )
        # Add lighting
        self.plotter.add_light(pv.Light(position=(2, 2, 3), light_type='camera light'))
        
        # Auto-fit camera to bounds with proper scaling
        self.plotter.reset_camera()
        # Zoom in to fill the view better
        self.plotter.camera.zoom(1.3)
        
        # Update info
        if not skip_calc:
            zoom_level = 3.5 / (self.mandel.x_max - self.mandel.x_min)
            info = (f"Resolution: {self.mandel.resolution}²\n"
                    f"Iterations: {self.mandel.max_iter}\n"
                    f"Zoom: {zoom_level:.2e}x\n"
                    f"Height: {self.mandel.height_scale:.2f}\n"
                    f"Points: {self.mandel.resolution**2:,}")
            self.info_label.setText(info)
        self.plotter.render()

    def zoom_out(self):
        """Zoom out to previous view"""
        if self.mandel.history:
            prev = self.mandel.history.pop()
            self.mandel.x_min, self.mandel.x_max = prev[0], prev[1]
            self.mandel.y_min, self.mandel.y_max = prev[2], prev[3]
            self.mandel.max_iter = prev[4]
            self.iter_spin.setValue(self.mandel.max_iter)
            self.recalculate()

    def reset(self):
        """Reset to default view"""
        self.mandel.x_min, self.mandel.x_max = -2.5, 1.0
        self.mandel.y_min, self.mandel.y_max = -1.25, 1.25
        self.mandel.max_iter = 256
        self.mandel.resolution = 500
        self.mandel.height_scale = 0.02
        self.mandel.color_offset = 0
        self.mandel.history.clear()
        self.res_spin.setValue(500)
        self.iter_spin.setValue(256)
        self.height_slider.setValue(2)
        self.color_slider.setValue(0)
        self.recalculate()

def main():
    print("=" * 70)
    print("3D MANDELBROT RELIEF EXPLORER WITH PYVISTA")
    print("=" * 70)
    print("\n✨ NEW FEATURE: 2D ZOOM MODE!")
    print(" Click '2D ZOOM MODE' button to select areas")
    print(" Draw a rectangle around any area to zoom")
    print(" Automatically returns to 3D view after selection")
    print("\n🎮 Controls:")
    print(" • Left-click drag in 3D: Rotate view")
    print(" • Scroll in 3D: Zoom camera")
    print(" • Height Scale slider: Adjust 3D relief")
    print(" • Color Shift slider: Change colors")
    print("\n🌟 Tips:")
    print(" • Colors now properly show the Mandelbrot pattern")
    print(" • Black = inside set, colors = escape times")
    print(" • Height stays consistent when zooming")
    print(" • Use 2D mode for precise zooming")
    print("\nStarting...\n")
    app = QtWidgets.QApplication(sys.argv)
    window = MandelbrotGUI()
    window.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()