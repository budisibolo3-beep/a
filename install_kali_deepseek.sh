#!/bin/bash
# Fixed installer for Kali Linux

echo "🛡️  Installing Kali Linux DeepSeek Assistant (Fixed for Kali)..."

# Check if we have the Python script
if [ ! -f "deepseek_assistant.py" ]; then
    echo "❌ Error: deepseek_assistant.py not found in current directory!"
    echo "Please make sure you're in the same directory as deepseek_assistant.py"
    exit 1
fi

# Install Python dependencies using apt (Kali method)
echo "📦 Installing Python dependencies via apt..."
sudo apt update
sudo apt install -y python3-openai python3-pip

# Alternative pip install in user space if needed
echo "📦 Installing additional Python packages in user space..."
pip3 install --user openai

# Create destination directory
echo "🔗 Installing assistant to /usr/local/bin..."
sudo mkdir -p /usr/local/bin

# Copy the Python script
sudo cp deepseek_assistant.py /usr/local/bin/deepseek_assistant.py
sudo chmod +x /usr/local/bin/deepseek_assistant.py

# Create wrapper scripts
echo "📝 Creating command wrappers..."

# Create deepseek wrapper
sudo tee /usr/local/bin/deepseek > /dev/null << 'EOF'
#!/bin/bash
python3 /usr/local/bin/deepseek_assistant.py "$@"
EOF

# Create ds wrapper  
sudo tee /usr/local/bin/ds > /dev/null << 'EOF'
#!/bin/bash
python3 /usr/local/bin/deepseek_assistant.py "$@"
EOF

# Make wrappers executable
sudo chmod +x /usr/local/bin/deepseek
sudo chmod +x /usr/local/bin/ds

# Create config directory
mkdir -p ~/.deepseek_kali

echo "✅ Installation complete!"
echo ""
echo "Usage:"
echo "  deepseek                          # Interactive mode"
echo "  ds                                # Shortcut for interactive mode" 
echo "  deepseek 'how to scan network'    # Direct question"
echo "  deepseek --history               # View command history"
echo ""
echo "First, configure your API key:"
echo "  deepseek --config YOUR_DEEPSEEK_API_KEY"
echo ""
echo "Make sure to reload your shell or run: source ~/.bashrc"