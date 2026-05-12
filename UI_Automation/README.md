# 🚀 Recruiterflow UI Automation Framework

A modern, clean, and maintainable test automation framework for Recruiterflow application testing.

## 📁 Project Structure

```
UI_Automation/
├── 📁 src/                     # Main source code
│   ├── 📁 page_objects/        # Page Object Model classes
│   ├── 📁 core/                # Core framework components
│   ├── 📁 utils/               # Utility functions
│   └── 📁 config/              # Configuration files
├── 📁 tests/                   # All test files
│   ├── 📁 e2e/                 # End-to-end tests
│   ├── 📁 integration/         # Integration tests
│   ├── 📁 unit/                # Unit tests
│   └── 📁 helpers/             # Test helper functions
├── 📁 data/                    # Test data files    
├── 📁 docs/                    # Documentation
├── 📁 logs/                    # Test execution logs
├── 📁 screenshots/             # Test failure screenshots
├── 📁 reports/                 # Test execution reports
├── pytest.ini                 # Pytest configuration
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## 🚀 Quick Start

### 1. Environment Setup

```bash
# Activate virtual environment
source /Users/danishfaraz/recruiterflow/py3venv/bin/activate

# Navigate to UI_Automation directory
cd /Users/danishfaraz/recruiterflow/recruithq/UI_Automation

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your actual credentials
nano .env
```

### 3. Run Tests

```bash
# Run all end-to-end tests
pytest tests/e2e/ -v

# Run specific test
pytest tests/e2e/test_candidates.py -v

# Run with fast optimizations
FAST_E2E=true pytest tests/e2e/ -v

# Run in headless mode
RUN_HEADLESS_BROWSER=true pytest tests/e2e/ -v
```

## 🧪 Test Categories

- **Unit Tests** (`tests/unit/`): Individual component testing
- **Integration Tests** (`tests/integration/`): Component interaction testing  
- **E2E Tests** (`tests/e2e/`): Complete workflow testing

## ⚡ Performance Optimizations

The framework includes several speed optimizations:

- **Image Loading Disabled**: Saves bandwidth and rendering time
- **Analytics Blocking**: Blocks tracking scripts and ads
- **Aggressive Timeouts**: Reduced wait times for faster execution
- **Conditional Validations**: Skip non-critical checks with `FAST_E2E=true`

### Speed Comparison

| Mode | Execution Time | Optimizations |
|------|----------------|---------------|
| **Standard** | 30+ minutes | Basic optimizations |
| **Fast Mode** | 15-18 minutes | All optimizations enabled |
| **Headless** | 8-12 minutes | Maximum speed |

## 🔧 Configuration Options

### Environment Variables

```bash
# Speed optimizations
FAST_E2E=true                    # Skip non-critical validations
RUN_HEADLESS_BROWSER=true        # Use headless Chrome

# Test configuration  
TEST_ENV=development             # Test environment
PYTHONPATH=.:src                 # Python import paths
```

### Browser Options

The framework automatically configures Chrome with:
- Images disabled
- Plugins disabled
- Extensions disabled
- Analytics/tracking blocked
- Optimized timeouts

## 📊 Test Execution

### Running Tests

```bash
# Development testing (visible browser)
pytest tests/e2e/test_main_workflow.py -v

# CI/CD testing (headless, fast)
FAST_E2E=true RUN_HEADLESS_BROWSER=true pytest tests/e2e/ -v

# Parallel execution
pytest tests/e2e/ -n auto

# With detailed reporting
pytest tests/e2e/ --html=reports/report.html --self-contained-html
```

### Test Reports

- **HTML Reports**: `reports/report.html`
- **Logs**: `logs/automation_YYYYMMDD.log`
- **Screenshots**: `screenshots/trigger_screenshot_folder/`

## 🛠️ Development

### Adding New Tests

1. **Page Objects**: Add to `src/page_objects/`
2. **Test Files**: Add to appropriate `tests/` subdirectory
3. **Test Data**: Add to `data/test_data.py`
4. **Utilities**: Add to `src/utils/`

### Code Organization

- **Clean Structure**: No duplicate files or directories
- **Proper Imports**: Uses absolute imports from `src/`
- **Separation of Concerns**: Tests, pages, utilities separated
- **Scalable**: Easy to add new components

## 🚨 Error Handling

The framework includes:

- **Server Error Detection**: Automatically detects HTTP 5xx errors
- **Screenshot Capture**: Takes screenshots on failures
- **Retry Mechanisms**: Automatic retry for flaky operations
- **Soft Assertions**: Continue tests after non-critical failures

## 📝 Contributing

1. Follow the existing project structure
2. Add tests for new functionality
3. Update documentation
4. Ensure all tests pass

## 🔍 Troubleshooting

### Common Issues

1. **Import Errors**: Ensure `PYTHONPATH=.:src` is set
2. **Driver Issues**: Check Chrome/ChromeDriver versions
3. **Timeout Errors**: Increase timeouts in slow environments
4. **Server Errors**: Check application availability

### Debug Mode

```bash
# Enable debug logging
pytest tests/e2e/ -v -s --log-cli-level=DEBUG
```

## 🎯 Benefits of Clean Structure

- ✅ **No Duplicate Files**: Single source of truth
- ✅ **Clear Organization**: Easy to navigate and maintain
- ✅ **Proper Imports**: No import confusion
- ✅ **Scalable**: Easy to add new tests and components
- ✅ **Fast Execution**: Optimized for speed
- ✅ **Maintainable**: Clean separation of concerns

## 📧 Support

For issues or questions, please check the documentation in `docs/` or contact the automation team.