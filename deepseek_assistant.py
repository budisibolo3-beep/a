#!/usr/bin/env python3
"""
Kali Linux DeepSeek AI Assistant
Fixed version for Kali Linux
"""

import os
import sys
import sqlite3
import json
import subprocess
import hashlib
import base64
import argparse
from datetime import datetime
from openai import OpenAI

class DeepSeekKaliAssistant:
    def __init__(self):
        self.config = self.load_config()
        if not self.config or 'api_key' not in self.config:
            print("❌ API key not configured. Run: deepseek --config YOUR_API_KEY")
            sys.exit(1)
            
        self.client = OpenAI(
            api_key=self.config['api_key'],
            base_url="https://api.deepseek.com"
        )
        self.history_db = os.path.expanduser("~/.deepseek_kali/history.db")
        os.makedirs(os.path.dirname(self.history_db), exist_ok=True)
        self.init_database()
        
    def load_config(self):
        """Load configuration from file"""
        config_path = os.path.expanduser("~/.deepseek_kali/config.json")
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r') as f:
                    return json.load(f)
            except:
                return None
        return None
    
    def init_database(self):
        """Initialize SQLite database for command history"""
        conn = sqlite3.connect(self.history_db)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS command_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                user_command TEXT,
                ai_response TEXT,
                executed_command TEXT,
                output TEXT,
                requires_root BOOLEAN,
                success BOOLEAN
            )
        ''')
        conn.commit()
        conn.close()
    
    def save_to_history(self, user_cmd, ai_response, exec_cmd=None, output=None, root=False, success=True):
        """Save command to history database"""
        conn = sqlite3.connect(self.history_db)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO command_history 
            (user_command, ai_response, executed_command, output, requires_root, success)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_cmd, ai_response, exec_cmd, output, root, success))
        conn.commit()
        conn.close()
    
    def query_deepseek(self, prompt):
        """Query DeepSeek AI with security context"""
        security_context = """
        You are a Kali Linux security assistant. Provide concise, safe commands for:
        - Penetration testing and security assessment
        - System administration and troubleshooting  
        - Network analysis and monitoring
        - File system repairs and recovery
        Always warn about potential risks and require explicit confirmation for dangerous operations.
        """
        
        try:
            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": security_context},
                    {"role": "user", "content": prompt}
                ],
                stream=False
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error: {str(e)}"
    
    def execute_command(self, command, requires_root=False):
        """Execute system command safely"""
        try:
            if requires_root:
                command = f"sudo {command}"
            
            result = subprocess.run(
                command, 
                shell=True, 
                capture_output=True, 
                text=True,
                timeout=60
            )
            
            return {
                'success': result.returncode == 0,
                'stdout': result.stdout,
                'stderr': result.stderr
            }
        except Exception as e:
            return {'success': False, 'stderr': str(e)}
    
    def interactive_mode(self):
        """Start interactive assistant mode"""
        print("🛡️  Kali Linux DeepSeek Assistant")
        print("Type 'exit' to quit, 'history' to view commands")
        print("=" * 50)
        
        while True:
            try:
                user_input = input("\n🔍 deepseek> ").strip()
                
                if user_input.lower() in ['exit', 'quit']:
                    break
                elif user_input.lower() == 'history':
                    self.show_recent_history()
                    continue
                elif not user_input:
                    continue
                
                print("🤖 Thinking...")
                ai_response = self.query_deepseek(user_input)
                print(f"\n💡 {ai_response}")
                
                # Check if we should execute a command
                if any(cmd in ai_response.lower() for cmd in ['sudo', 'nmap', 'msfconsole', 'apt', 'systemctl']):
                    execute = input("\n🚀 Execute suggested command? (y/N): ").strip().lower()
                    if execute == 'y':
                        # Extract first command line (simplified)
                        lines = ai_response.split('\n')
                        command_to_run = None
                        requires_root = 'sudo' in ai_response
                        
                        for line in lines:
                            line = line.strip()
                            if line.startswith('`') and '`' in line:
                                command_to_run = line.strip('`').strip()
                                break
                            elif line.startswith('sudo') or any(line.startswith(cmd) for cmd in ['nmap', 'apt', 'systemctl']):
                                command_to_run = line
                                break
                        
                        if command_to_run:
                            print(f"⚡ Executing: {command_to_run}")
                            result = self.execute_command(command_to_run, requires_root)
                            
                            if result['success']:
                                print("✅ Command executed successfully")
                                if result['stdout']:
                                    print(f"Output: {result['stdout'][:500]}...")
                            else:
                                print("❌ Command failed")
                                if result['stderr']:
                                    print(f"Error: {result['stderr']}")
                            
                            self.save_to_history(
                                user_input, ai_response, command_to_run,
                                result['stdout'] or result['stderr'],
                                requires_root, result['success']
                            )
                        else:
                            print("❌ No clear command found")
                            self.save_to_history(user_input, ai_response)
                    else:
                        self.save_to_history(user_input, ai_response)
                else:
                    self.save_to_history(user_input, ai_response)
                
            except KeyboardInterrupt:
                print("\n👋 Exiting...")
                break
            except Exception as e:
                print(f"❌ Error: {str(e)}")
    
    def show_recent_history(self, limit=10):
        """Show recent command history"""
        conn = sqlite3.connect(self.history_db)
        cursor = conn.cursor()
        cursor.execute('''
            SELECT timestamp, user_command, executed_command, success 
            FROM command_history ORDER BY timestamp DESC LIMIT ?
        ''', (limit,))
        
        print(f"\n📜 Last {limit} commands:")
        for row in cursor.fetchall():
            status = "✅" if row[3] else "❌"
            executed = f" → {row[2]}" if row[2] else ""
            print(f"{status} {row[0]} | {row[1]}{executed}")
        conn.close()

def main():
    parser = argparse.ArgumentParser(description='Kali Linux DeepSeek Assistant')
    parser.add_argument('command', nargs='?', help='Direct command to execute')
    parser.add_argument('--history', action='store_true', help='Show command history')
    parser.add_argument('--config', help='Set API key')
    
    args = parser.parse_args()
    
    if args.config:
        setup_configuration(args.config)
        return
    
    assistant = DeepSeekKaliAssistant()
    
    if args.history:
        assistant.show_recent_history(20)
    elif args.command:
        ai_response = assistant.query_deepseek(args.command)
        print(f"💡 {ai_response}")
        assistant.save_to_history(args.command, ai_response)
    else:
        assistant.interactive_mode()

def setup_configuration(api_key):
    """Setup configuration directory and API key"""
    config_dir = os.path.expanduser("~/.deepseek_kali")
    os.makedirs(config_dir, exist_ok=True)
    
    config = {
        "api_key": api_key,
        "max_history": 1000000
    }
    
    config_path = os.path.join(config_dir, "config.json")
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)
    
    print("✅ Configuration saved!")
    print(f"📁 Config location: {config_path}")

if __name__ == "__main__":
    main()