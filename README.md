# 🤖 Autonomous AI Coding Agent System

A fully autonomous AI coding system that works on your projects in the background using your local Ollama models. This system can analyze, optimize, test, and monitor your code projects using CrewAI and specialized AI agents.

## ✨ Features

- **🔍 Autonomous Project Analysis** - Deep analysis of project structure, dependencies, and code quality
- **⚡ Code Optimization** - Automatic refactoring, performance improvements, and best practice enforcement  
- **🧪 Comprehensive Testing** - Unit tests, integration tests, and quality assurance
- **📊 Real-time Monitoring** - Watch file changes and optimize code continuously
- **🚀 Deployment Preparation** - Docker setup, environment config, and production readiness
- **🔒 100% Local & Private** - Uses your local Ollama models, no data leaves your machine
- **🎯 Multi-Agent System** - Specialized agents for different coding tasks using CrewAI

## 🛠️ System Architecture

The system uses **CrewAI** (standalone framework, no LangChain dependencies) with specialized agents:

- **🔬 Project Analyzer Agent** - Uses DeepSeek-R1 8B for deep reasoning and analysis
- **⚡ Code Optimizer Agent** - Uses DeepSeek-Coder 1.3B for code improvements
- **🧪 Testing Agent** - Uses Mistral 7B for comprehensive testing
- **🚀 Deployment Agent** - Uses Mistral 7B for DevOps and deployment tasks

## 📋 Requirements

- **macOS** with Python 3.8+
- **Ollama** installed and running
- **Required Models**: `deepseek-coder:1.3b`, `deepseek-r1:8b`, `mistral:latest`
- **VS Code** (recommended for integration)

## 🚀 Quick Setup

1. **Download all files to a directory** (e.g., `~/ai-coder-system/`)

2. **Make setup script executable and run it:**
```bash
chmod +x setup_ai_coder.sh
./setup_ai_coder.sh
```

The setup script will:
- ✅ Verify Ollama installation and models
- ✅ Create Python virtual environment
- ✅ Install all dependencies
- ✅ Set up configuration files
- ✅ Create command-line tools
- ✅ Test the installation

3. **Make the command script executable:**
```bash
chmod +x ai-code-bot
```

## 🎯 Usage

### Basic Usage

```bash
# Analyze current directory
./ai-code-bot .

# Full analysis of a specific project
./ai-code-bot /path/to/your/project

# Monitor a project continuously (background optimization)
./ai-code-bot /path/to/your/project monitor

# Just analyze without optimizing
./ai-code-bot /path/to/your/project analyze
```

### For Your Deepankar Project Folders

```bash
# Navigate to your Deepankar Project directory
cd "/Users/admin/Documents/Deepankar Project"

# Analyze and optimize your SEO audit service
./ai-code-bot seo-audit-service full

# Monitor your Unity game project
./ai-code-bot Dharma-Yatra-Game monitor

# Optimize your trading automation
./ai-code-bot trading-bot optimize

# Test any web project
./ai-code-bot web-project test
```

## 🎛️ Available Modes

| Mode | Description | Use Case |
|------|-------------|----------|
| `full` | Complete analysis, optimization, testing, deployment prep | **Default** - Comprehensive project improvement |
| `analyze` | Project analysis only | Understanding project structure and issues |
| `optimize` | Code optimization and refactoring | Improving existing code quality |
| `test` | Testing and quality assurance | Ensuring code works properly |
| `monitor` | **Continuous monitoring** | Real-time optimization as you code |

## 🔧 Configuration

Each project can have its own `.ai_coder_config.json`:

```json
{
    "project_name": "My Project",
    "ollama_models": {
        "coder": "deepseek-coder:1.3b",
        "reasoner": "deepseek-r1:8b", 
        "general": "mistral:latest"
    },
    "monitoring": {
        "enabled": true,
        "check_interval": 300,
        "auto_optimize": true,
        "auto_test": true
    },
    "optimization": {
        "enable_auto_format": true,
        "enable_auto_lint": true,
        "enable_auto_docs": true
    }
}
```

## 📊 What the AI Agent Does

### 🔍 Analysis Phase
- **Project Structure** - Analyzes file organization, dependencies, technologies
- **Code Quality** - Identifies code smells, anti-patterns, security issues
- **Documentation** - Checks for missing README, comments, documentation
- **Testing Coverage** - Identifies untested code and missing test files

### ⚡ Optimization Phase  
- **Code Refactoring** - Improves code structure and readability
- **Performance** - Optimizes algorithms and data structures
- **Best Practices** - Applies language-specific best practices
- **Error Handling** - Adds proper error handling and logging

### 🧪 Testing Phase
- **Unit Tests** - Creates tests for individual functions
- **Integration Tests** - Tests component interactions
- **End-to-End Tests** - Tests complete user workflows
- **Quality Metrics** - Measures code coverage and quality

### 🚀 Deployment Phase
- **Docker Setup** - Creates Dockerfile and docker-compose
- **Environment Config** - Sets up environment variables
- **CI/CD** - Creates deployment scripts and workflows
- **Monitoring** - Sets up logging and monitoring

## 🎮 Monitor Mode - The Autonomous Worker

The **monitor mode** is where the AI truly works autonomously:

```bash
./ai-code-bot /path/to/project monitor
```

In monitor mode, the AI:
- 👁️ **Watches** all file changes in real-time
- 🔄 **Analyzes** each change for potential issues
- ⚡ **Optimizes** code automatically when safe
- 🧪 **Runs tests** to ensure nothing breaks
- 📈 **Learns** from your coding patterns
- 🔔 **Reports** what it's doing

Press `Ctrl+C` to stop monitoring.

## 📁 File Structure

```
ai-coder-system/
├── ai_coder_agent.py          # Main autonomous agent system
├── requirements.txt           # Python dependencies  
├── setup_ai_coder.sh         # Setup script
├── ai-code-bot               # Simple command interface
├── README.md                 # This file
└── .ai_coder_config.json     # Sample configuration
```

## 🚨 Troubleshooting

### Ollama Issues
```bash
# Check if Ollama is running
pgrep -f "ollama serve"

# Start Ollama if not running
ollama serve &

# Test API connection
curl http://localhost:11434/api/tags
```

### Missing Models
```bash
# Download required models
ollama pull deepseek-coder:1.3b
ollama pull deepseek-r1:8b  
ollama pull mistral:latest
```

### Permission Issues
```bash
# Make scripts executable
chmod +x setup_ai_coder.sh
chmod +x ai-code-bot
```

### Python Environment Issues
```bash
# Recreate virtual environment
rm -rf venv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 🎯 Example Workflow

Let's say you want the AI to work on your Unity game project:

```bash
# Navigate to your projects
cd "/Users/admin/Documents/Deepankar Project"

# Start full autonomous analysis and optimization
./ai-code-bot Dharma-Yatra-Game full
```

The AI will:
1. 🔍 **Analyze** your Unity project structure, C# scripts, assets
2. ⚡ **Optimize** your code for performance and readability
3. 🧪 **Test** your scripts and game logic
4. 📋 **Generate** a comprehensive report with recommendations
5. 💾 **Save** results to `.ai_coder_results_TIMESTAMP.json`

Or for continuous monitoring while you develop:

```bash
# Start monitoring mode (runs in background)
./ai-code-bot Dharma-Yarta-Game monitor
```

The AI will watch your files and optimize them as you code!

## 🔗 Integration with VS Code

The AI works great with your existing VS Code + Continue setup:

1. **VS Code Continue Extension** - For interactive AI chat and code completion
2. **AI Coder Agent** - For autonomous background optimization
3. **Local Ollama Models** - Shared between both systems

Use Continue for interactive coding help, and run the AI Coder Agent for autonomous project improvement.

## 🎉 Advanced Features

### Custom Tools Integration
The system supports custom tools through the MCP (Model Context Protocol):

- **Git Integration** - Automatic commit message generation and branch management
- **Database Tools** - SQL query optimization and schema analysis
- **API Testing** - Automatic endpoint testing and documentation
- **Security Scanning** - Vulnerability detection and fixes

### Multi-Project Management
Run the AI on multiple projects simultaneously:

```bash
# Terminal 1: Monitor web project
./ai-code-bot web-app monitor

# Terminal 2: Monitor game project  
./ai-code-bot unity-game monitor

# Terminal 3: Optimize API project
./ai-code-bot api-service optimize
```

## 📈 Performance Tips

1. **Start Small** - Begin with `analyze` mode to understand what the AI will do
2. **Use Monitor Mode** - Let the AI work continuously while you develop
3. **Review Results** - Check the generated reports and learn from AI suggestions
4. **Customize Config** - Adjust settings per project for optimal results
5. **Regular Cleanup** - Old result files can be deleted safely

## 🎯 Perfect for Your Workflow

This system is designed specifically for developers like you who:
- 🚀 Work on multiple projects simultaneously  
- 🔒 Want privacy (100% local AI)
- ⚡ Need continuous code optimization
- 🧪 Want comprehensive testing
- 📈 Seek to improve coding skills through AI feedback

The AI becomes your autonomous coding partner, working behind the scenes to keep your projects optimized, tested, and deployment-ready!

## 📞 Support

Check the logs for detailed information:
- **Execution logs**: `ai_coder.log` 
- **Results**: `.ai_coder_results_*.json` files in your project directories
- **Configuration**: `.ai_coder_config.json` in each project

Happy coding with your AI assistant! 🚀🤖