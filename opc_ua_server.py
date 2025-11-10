"""
Simple OPC UA Server with Qt GUI
This server exposes two variables:
- A: Boolean variable
- B: Integer variable
"""

import sys
import asyncio
from asyncua import Server, ua
from asyncua.common.methods import uamethod
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QLineEdit, QPushButton, 
                             QGroupBox, QCheckBox, QSpinBox)
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtGui import QFont
import logging


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class OPCUAServerThread(QThread):
    """Thread to run the OPC UA server"""
    server_started = pyqtSignal(str)  # Signal to emit server URL
    variable_a_changed = pyqtSignal(bool)  # Signal when variable A changes
    variable_b_changed = pyqtSignal(int)   # Signal when variable B changes
    
    def __init__(self):
        super().__init__()
        self.server = None
        self.var_a = None
        self.var_b = None
        self.running = True
        self.loop = None
        
    async def setup_server(self):
        """Setup OPC UA server with variables"""
        from asyncua import ua
        import socket
        
        self.server = Server()
        await self.server.init()
        
        # Set server endpoint - MUST use address that clients can connect to
        # Using localhost instead of 0.0.0.0 for B&R compatibility
        endpoint_url = "opc.tcp://localhost:4840/freeopcua/server/"
        self.server.set_endpoint(endpoint_url)
        self.server.set_server_name("Simple OPC UA Server")
        
        # Disable all security for B&R compatibility  
        self.server.set_security_policy([ua.SecurityPolicyType.NoSecurity])
        
        # Set application URI
        self.server.application_uri = "urn:freeopcua:python:server"
        
        logger.info(f"Server endpoint configured: {endpoint_url}")
        
        # Setup namespace
        uri = "http://examples.freeopcua.github.io"
        idx = await self.server.register_namespace(uri)
        logger.info(f"Registered namespace '{uri}' with index: {idx}")
        
        # Get Objects node
        objects = self.server.get_objects_node()
        
        # Create a new object to hold our variables
        myobj = await objects.add_object(idx, "TestVariables")
        logger.info(f"Created object 'TestVariables' with NodeId: {myobj.nodeid}")
        
        # Add Variable A (Boolean)
        self.var_a = await myobj.add_variable(idx, "A", True)
        await self.var_a.set_writable()
        logger.info(f"Created Variable A (Boolean) with NodeId: {self.var_a.nodeid}")
        
        # Add Variable B (Integer)
        self.var_b = await myobj.add_variable(idx, "B", 0)
        await self.var_b.set_writable()
        logger.info(f"Created Variable B (Integer) with NodeId: {self.var_b.nodeid}")
        
        logger.info("Server setup complete")
        
    async def monitor_variables(self):
        """Monitor variable changes from clients"""
        while self.running:
            try:
                # Read current values
                val_a = await self.var_a.read_value()
                val_b = await self.var_b.read_value()
                
                # Emit signals to update UI
                self.variable_a_changed.emit(bool(val_a))
                self.variable_b_changed.emit(int(val_b))
                
                await asyncio.sleep(0.5)  # Poll every 500ms
            except Exception as e:
                logger.error(f"Error monitoring variables: {e}")
                await asyncio.sleep(1)
                
    async def run_server(self):
        """Run the OPC UA server"""
        try:
            await self.setup_server()
            
            # Start the server
            async with self.server:
                endpoint = self.server.endpoint.geturl()
                self.server_started.emit(endpoint)
                logger.info(f"========================================")
                logger.info(f"OPC UA Server Started Successfully")
                logger.info(f"Endpoint: {endpoint}")
                logger.info(f"Waiting for client connections...")
                logger.info(f"========================================")
                
                # Start monitoring variables
                await self.monitor_variables()
                
        except Exception as e:
            logger.error(f"Server error: {e}")
            
    def run(self):
        """QThread run method"""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self.run_server())
        
    def stop(self):
        """Stop the server"""
        self.running = False
        
    async def set_variable_a(self, value: bool):
        """Set variable A value"""
        if self.var_a:
            await self.var_a.write_value(value)
            
    async def set_variable_b(self, value: int):
        """Set variable B value"""
        if self.var_b:
            await self.var_b.write_value(value)
            
    def set_var_a_sync(self, value: bool):
        """Synchronous wrapper to set variable A"""
        if self.loop and self.var_a:
            asyncio.run_coroutine_threadsafe(self.set_variable_a(value), self.loop)
            
    def set_var_b_sync(self, value: int):
        """Synchronous wrapper to set variable B"""
        if self.loop and self.var_b:
            asyncio.run_coroutine_threadsafe(self.set_variable_b(value), self.loop)


class MainWindow(QMainWindow):
    """Main window with server information and variable controls"""
    
    def __init__(self):
        super().__init__()
        self.server_thread = None
        self.init_ui()
        
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("OPC UA Server - Test Interface")
        self.setMinimumSize(600, 400)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Title
        title_label = QLabel("OPC UA Server")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title_label)
        
        # Server information group
        server_group = QGroupBox("Server Information")
        server_layout = QVBoxLayout()
        server_group.setLayout(server_layout)
        
        # Server endpoint
        endpoint_layout = QHBoxLayout()
        endpoint_layout.addWidget(QLabel("Server Endpoint:"))
        self.endpoint_edit = QLineEdit()
        self.endpoint_edit.setReadOnly(True)
        self.endpoint_edit.setText("Starting...")
        endpoint_layout.addWidget(self.endpoint_edit)
        server_layout.addLayout(endpoint_layout)
        
        # Server status
        status_layout = QHBoxLayout()
        status_layout.addWidget(QLabel("Status:"))
        self.status_label = QLabel("Starting server...")
        self.status_label.setStyleSheet("color: orange;")
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()
        server_layout.addLayout(status_layout)
        
        main_layout.addWidget(server_group)
        
        # Variables group
        variables_group = QGroupBox("Variables")
        variables_layout = QVBoxLayout()
        variables_group.setLayout(variables_layout)
        
        # Variable A (Boolean)
        var_a_layout = QHBoxLayout()
        var_a_label = QLabel("Variable A (Boolean):")
        var_a_label.setMinimumWidth(180)
        var_a_layout.addWidget(var_a_label)
        
        self.var_a_checkbox = QCheckBox()
        self.var_a_checkbox.setChecked(True)
        self.var_a_checkbox.stateChanged.connect(self.on_var_a_changed)
        var_a_layout.addWidget(self.var_a_checkbox)
        
        self.var_a_value_label = QLabel("Current Value: True")
        self.var_a_value_label.setStyleSheet("color: blue; font-weight: bold;")
        var_a_layout.addWidget(self.var_a_value_label)
        var_a_layout.addStretch()
        
        variables_layout.addLayout(var_a_layout)
        
        # Variable B (Integer)
        var_b_layout = QHBoxLayout()
        var_b_label = QLabel("Variable B (Integer):")
        var_b_label.setMinimumWidth(180)
        var_b_layout.addWidget(var_b_label)
        
        self.var_b_spinbox = QSpinBox()
        self.var_b_spinbox.setRange(-1000000, 1000000)
        self.var_b_spinbox.setValue(0)
        self.var_b_spinbox.valueChanged.connect(self.on_var_b_changed)
        var_b_layout.addWidget(self.var_b_spinbox)
        
        self.var_b_value_label = QLabel("Current Value: 0")
        self.var_b_value_label.setStyleSheet("color: blue; font-weight: bold;")
        var_b_layout.addWidget(self.var_b_value_label)
        var_b_layout.addStretch()
        
        variables_layout.addLayout(var_b_layout)
        
        main_layout.addWidget(variables_group)
        
        # Info label
        info_label = QLabel(
            "Note: Changes can be made from this UI or from OPC UA clients.\n"
            "The current values shown above update automatically."
        )
        info_label.setWordWrap(True)
        info_label.setStyleSheet("color: gray; font-style: italic;")
        main_layout.addWidget(info_label)
        
        main_layout.addStretch()
        
        # Start the server
        self.start_server()
        
    def start_server(self):
        """Start the OPC UA server in a separate thread"""
        self.server_thread = OPCUAServerThread()
        self.server_thread.server_started.connect(self.on_server_started)
        self.server_thread.variable_a_changed.connect(self.on_var_a_updated)
        self.server_thread.variable_b_changed.connect(self.on_var_b_updated)
        self.server_thread.start()
        
    def on_server_started(self, endpoint: str):
        """Called when server starts successfully"""
        self.endpoint_edit.setText(endpoint)
        self.status_label.setText("Running")
        self.status_label.setStyleSheet("color: green; font-weight: bold;")
        logger.info(f"UI updated with endpoint: {endpoint}")
        
    def on_var_a_changed(self, state):
        """Called when checkbox state changes"""
        value = state == Qt.Checked
        if self.server_thread:
            self.server_thread.set_var_a_sync(value)
            
    def on_var_b_changed(self, value):
        """Called when spinbox value changes"""
        if self.server_thread:
            self.server_thread.set_var_b_sync(value)
            
    def on_var_a_updated(self, value: bool):
        """Update UI when variable A changes"""
        self.var_a_value_label.setText(f"Current Value: {value}")
        # Update checkbox without triggering the changed signal
        self.var_a_checkbox.blockSignals(True)
        self.var_a_checkbox.setChecked(value)
        self.var_a_checkbox.blockSignals(False)
        
    def on_var_b_updated(self, value: int):
        """Update UI when variable B changes"""
        self.var_b_value_label.setText(f"Current Value: {value}")
        # Update spinbox without triggering the changed signal
        self.var_b_spinbox.blockSignals(True)
        self.var_b_spinbox.setValue(value)
        self.var_b_spinbox.blockSignals(False)
        
    def closeEvent(self, event):
        """Handle window close event"""
        if self.server_thread:
            self.server_thread.stop()
            self.server_thread.quit()
            self.server_thread.wait(3000)  # Wait up to 3 seconds
        event.accept()


def main():
    """Main entry point"""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()

