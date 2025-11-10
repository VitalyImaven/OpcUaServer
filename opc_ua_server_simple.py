"""
Simple OPC UA Server using opcua-python (synchronous)
More compatible with B&R clients
"""

import sys
import time
from opcua import Server
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QLabel, QLineEdit, QGroupBox, QCheckBox, QSpinBox)
from PyQt5.QtCore import QThread, pyqtSignal, Qt, QTimer
from PyQt5.QtGui import QFont
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OPCUAServerThread(QThread):
    """Thread to run the OPC UA server"""
    server_started = pyqtSignal(str)
    variable_a_changed = pyqtSignal(bool)
    variable_b_changed = pyqtSignal(int)
    
    def __init__(self):
        super().__init__()
        self.server = None
        self.var_a = None
        self.var_b = None
        self.running = True
        
    def setup_server(self):
        """Setup OPC UA server"""
        from opcua import ua
        
        self.server = Server()
        
        # CRITICAL: B&R clients expect endpoint WITHOUT path suffix!
        # B&R format: opc.tcp://host:port (NO /freeopcua/server/ path!)
        endpoint_url = "opc.tcp://127.0.0.1:4840"
        
        self.server.set_endpoint(endpoint_url)
        self.server.set_server_name("Simple OPC UA Server")
        
        # Set security to None explicitly  
        self.server.set_security_policy([ua.SecurityPolicyType.NoSecurity])
        
        logger.info(f"Server configured with endpoint: {endpoint_url}")
        
        # Setup namespace
        uri = "http://examples.freeopcua.github.io"
        idx = self.server.register_namespace(uri)
        logger.info(f"Registered namespace '{uri}' with index: {idx}")
        
        # Get Objects node
        objects = self.server.get_objects_node()
        
        # Create folder for variables
        myfolder = objects.add_folder(idx, "TestVariables")
        logger.info(f"Created folder 'TestVariables'")
        
        # Add Variable A (Boolean)
        self.var_a = myfolder.add_variable(idx, "A", True)
        self.var_a.set_writable()
        logger.info(f"Created Variable A (Boolean) NodeId: {self.var_a.nodeid}")
        
        # Add Variable B (Integer) 
        self.var_b = myfolder.add_variable(idx, "B", 0)
        self.var_b.set_writable()
        logger.info(f"Created Variable B (Integer) NodeId: {self.var_b.nodeid}")
        
        logger.info("Server setup complete")
        
    def run(self):
        """QThread run method"""
        try:
            self.setup_server()
            self.server.start()
            
            endpoint = self.server.endpoint.geturl()
            self.server_started.emit(endpoint)
            logger.info("="*50)
            logger.info("OPC UA Server Started Successfully")
            logger.info(f"Endpoint: {endpoint}")
            logger.info("Waiting for client connections...")
            logger.info("="*50)
            
            # Monitor variables
            while self.running:
                try:
                    val_a = self.var_a.get_value()
                    val_b = self.var_b.get_value()
                    
                    self.variable_a_changed.emit(bool(val_a))
                    self.variable_b_changed.emit(int(val_b))
                    
                    time.sleep(0.5)
                except Exception as e:
                    logger.error(f"Error monitoring: {e}")
                    time.sleep(1)
                    
        except Exception as e:
            logger.error(f"Server error: {e}")
        finally:
            if self.server:
                self.server.stop()
                
    def stop(self):
        """Stop the server"""
        self.running = False
        
    def set_var_a(self, value: bool):
        """Set variable A"""
        if self.var_a:
            self.var_a.set_value(value)
            
    def set_var_b(self, value: int):
        """Set variable B"""
        if self.var_b:
            self.var_b.set_value(value)


class MainWindow(QMainWindow):
    """Main window"""
    
    def __init__(self):
        super().__init__()
        self.server_thread = None
        self.init_ui()
        
    def init_ui(self):
        """Initialize UI"""
        self.setWindowTitle("OPC UA Server - Test Interface")
        self.setMinimumSize(600, 400)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Title
        title = QLabel("OPC UA Server")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)
        
        # Server info
        server_group = QGroupBox("Server Information")
        server_layout = QVBoxLayout()
        server_group.setLayout(server_layout)
        
        # Endpoint
        endpoint_label = QLabel("Server Endpoint:")
        server_layout.addWidget(endpoint_label)
        self.endpoint_edit = QLineEdit()
        self.endpoint_edit.setReadOnly(True)
        self.endpoint_edit.setText("Starting...")
        server_layout.addWidget(self.endpoint_edit)
        
        # Status
        self.status_label = QLabel("Status: Starting...")
        self.status_label.setStyleSheet("color: orange;")
        server_layout.addWidget(self.status_label)
        
        main_layout.addWidget(server_group)
        
        # Variables
        var_group = QGroupBox("Variables")
        var_layout = QVBoxLayout()
        var_group.setLayout(var_layout)
        
        # Variable A
        self.var_a_checkbox = QCheckBox("Variable A (Boolean)")
        self.var_a_checkbox.setChecked(True)
        self.var_a_checkbox.stateChanged.connect(self.on_var_a_changed)
        var_layout.addWidget(self.var_a_checkbox)
        
        self.var_a_value = QLabel("Current Value: True")
        self.var_a_value.setStyleSheet("color: blue; font-weight: bold;")
        var_layout.addWidget(self.var_a_value)
        
        # Variable B
        var_b_label = QLabel("Variable B (Integer):")
        var_layout.addWidget(var_b_label)
        
        self.var_b_spinbox = QSpinBox()
        self.var_b_spinbox.setRange(-1000000, 1000000)
        self.var_b_spinbox.setValue(0)
        self.var_b_spinbox.valueChanged.connect(self.on_var_b_changed)
        var_layout.addWidget(self.var_b_spinbox)
        
        self.var_b_value = QLabel("Current Value: 0")
        self.var_b_value.setStyleSheet("color: blue; font-weight: bold;")
        var_layout.addWidget(self.var_b_value)
        
        main_layout.addWidget(var_group)
        main_layout.addStretch()
        
        # Start server
        self.start_server()
        
    def start_server(self):
        """Start server thread"""
        self.server_thread = OPCUAServerThread()
        self.server_thread.server_started.connect(self.on_server_started)
        self.server_thread.variable_a_changed.connect(self.on_var_a_updated)
        self.server_thread.variable_b_changed.connect(self.on_var_b_updated)
        self.server_thread.start()
        
    def on_server_started(self, endpoint):
        """Server started callback"""
        self.endpoint_edit.setText(endpoint)
        self.status_label.setText("Status: Running")
        self.status_label.setStyleSheet("color: green; font-weight: bold;")
        
    def on_var_a_changed(self, state):
        """Variable A changed from UI"""
        value = state == Qt.Checked
        if self.server_thread:
            self.server_thread.set_var_a(value)
            
    def on_var_b_changed(self, value):
        """Variable B changed from UI"""
        if self.server_thread:
            self.server_thread.set_var_b(value)
            
    def on_var_a_updated(self, value):
        """Variable A updated from server"""
        self.var_a_value.setText(f"Current Value: {value}")
        self.var_a_checkbox.blockSignals(True)
        self.var_a_checkbox.setChecked(value)
        self.var_a_checkbox.blockSignals(False)
        
    def on_var_b_updated(self, value):
        """Variable B updated from server"""
        self.var_b_value.setText(f"Current Value: {value}")
        self.var_b_spinbox.blockSignals(True)
        self.var_b_spinbox.setValue(value)
        self.var_b_spinbox.blockSignals(False)
        
    def closeEvent(self, event):
        """Window close"""
        if self.server_thread:
            self.server_thread.stop()
            self.server_thread.quit()
            self.server_thread.wait(3000)
        event.accept()


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()

