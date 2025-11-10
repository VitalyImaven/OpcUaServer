# Simple OPC UA Server for Testing

A Python-based OPC UA server with a Qt graphical interface, designed for testing OPC UA clients (like BINDAR PLC clients).

## Features

- **Two Test Variables:**
  - **Variable A**: Boolean type (True/False)
  - **Variable B**: Integer type (numeric values)

- **Qt GUI Interface showing:**
  - Server endpoint URL
  - Server status
  - Real-time variable values
  - Controls to change variable values from the server side

- **Bidirectional updates:**
  - Changes made from the UI are reflected in the OPC UA server
  - Changes made by OPC UA clients are reflected in the UI

## Requirements

- Python 3.7 or higher
- PyQt5
- asyncua (Python OPC UA library)

## Installation

1. Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Usage

1. Start the server:

```bash
python opc_ua_server.py
```

2. The GUI window will open and display:
   - **Server Endpoint**: The URL to connect your OPC UA client to (typically `opc.tcp://0.0.0.0:4840/freeopcua/server/`)
   - **Variable A**: Boolean variable with a checkbox to toggle
   - **Variable B**: Integer variable with a spin box to adjust

3. Connect your BINDAR PLC client to the server endpoint shown in the UI

4. Access the variables at these node paths:
   - **Variable A**: `ns=2;i=2` or browse to `Objects/TestVariables/A`
   - **Variable B**: `ns=2;i=3` or browse to `Objects/TestVariables/B`

## Testing Your Client

1. **Read Operations**: Your client should be able to read the current values of A and B
2. **Write Operations**: Your client can write new values to A and B, and you'll see the changes reflected in the UI
3. **Server-side Changes**: You can also change values from the UI, and your client should see these updates

## Server Details

- **Endpoint**: `opc.tcp://0.0.0.0:4840/freeopcua/server/`
- **Namespace URI**: `http://examples.freeopcua.github.io`
- **Object Path**: `Objects/TestVariables/`
  - Variable A (Boolean)
  - Variable B (Integer)

## Troubleshooting

- **Port already in use**: If port 4840 is already in use, you can modify the endpoint in `opc_ua_server.py` (line 53)
- **Firewall issues**: Make sure your firewall allows connections on port 4840
- **Connection from remote machines**: The server binds to `0.0.0.0`, which means it accepts connections from any network interface. Connect using your machine's IP address from remote clients.

## Notes

- The server polls variable changes every 500ms to update the UI
- Both variables are set as writable, allowing your clients to modify them
- The server runs on a separate thread to keep the UI responsive

## License

This is a simple test tool provided as-is for development and testing purposes.

