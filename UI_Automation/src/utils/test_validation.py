"""
Test environment validation utilities.
This module provides tools to validate test environment integrity and prevent runtime failures.
"""

import sys
import os
import inspect
from typing import List, Dict, Set, Any, Optional
from unittest.mock import MagicMock
import importlib

# Add tests root to path
current_dir = os.path.dirname(os.path.abspath(__file__))
tests_root = os.path.abspath(os.path.join(current_dir, '..'))
sys.path.insert(0, tests_root)


class TestEnvironmentValidator:
    """Validates test environment integrity and compatibility."""
    
    def __init__(self):
        self.validation_results = {}
        self.errors = []
        self.warnings = []
    
    def validate_selenium_helpers(self) -> Dict[str, Any]:
        """Validate SeleniumHelpers class integrity."""
        try:
            from utils import SeleniumHelpers
            
            # Create mock driver for testing
            mock_driver = MagicMock()
            helper = SeleniumHelpers(mock_driver)
            
            # Required methods based on usage in test files
            required_methods = {
                'validate_and_fill_field': {
                    'signature': ['locator', 'text'],
                    'return_type': 'bool',
                    'description': 'Fill form fields'
                },
                'click_button': {
                    'signature': ['xpath'],
                    'return_type': 'bool', 
                    'description': 'Click buttons'
                },
                'create_option_in_dropdown': {
                    'signature': ['input_xpath', 'options_xpath', 'option_text'],
                    'return_type': 'bool',
                    'description': 'Create dropdown options'
                },
                'select_dropdown_item_by_text': {
                    'signature': ['trigger_xpath', 'item_text'],
                    'return_type': 'bool',
                    'description': 'Select dropdown items'
                },
                'wait_for_element': {
                    'signature': ['locator'],
                    'return_type': 'WebElement',
                    'description': 'Wait for elements'
                },
                'click_element': {
                    'signature': ['locator'],
                    'return_type': 'bool',
                    'description': 'Click elements'
                }
            }
            
            results = {
                'class_exists': True,
                'instantiable': True,
                'methods': {},
                'missing_methods': [],
                'extra_methods': [],
                'all_methods': []
            }
            
            # Check each required method
            all_methods = [method for method in dir(helper) if not method.startswith('_')]
            results['all_methods'] = all_methods
            
            for method_name, requirements in required_methods.items():
                if hasattr(helper, method_name):
                    method = getattr(helper, method_name)
                    signature = inspect.signature(method)
                    
                    results['methods'][method_name] = {
                        'exists': True,
                        'callable': callable(method),
                        'signature': str(signature),
                        'parameters': list(signature.parameters.keys()),
                        'requirements': requirements
                    }
                else:
                    results['missing_methods'].append(method_name)
                    results['methods'][method_name] = {
                        'exists': False,
                        'requirements': requirements
                    }
            
            # Check for extra methods (informational)
            expected_methods = set(required_methods.keys())
            actual_methods = set(all_methods)
            results['extra_methods'] = list(actual_methods - expected_methods)
            
            return results
            
        except ImportError as e:
            return {
                'class_exists': False,
                'error': f"Failed to import SeleniumHelpers: {e}",
                'missing_methods': list(required_methods.keys())
            }
        except Exception as e:
            return {
                'class_exists': True,
                'instantiable': False,
                'error': f"Failed to instantiate SeleniumHelpers: {e}"
            }
    
    def validate_page_objects(self) -> Dict[str, Any]:
        """Validate page object classes."""
        page_objects = [
            'page_objects.login_page.LoginPage',
            'page_objects.base_page.UserProfile',
            'page_objects.candidates_page.CandidatesPage'
        ]
        
        results = {}
        
        for page_object in page_objects:
            try:
                module_name, class_name = page_object.rsplit('.', 1)
                module = importlib.import_module(module_name)
                page_class = getattr(module, class_name)
                
                # Check if it has validate_and_fill_field method
                has_fill_method = hasattr(page_class, 'validate_and_fill_field')
                
                results[page_object] = {
                    'exists': True,
                    'has_fill_method': has_fill_method,
                    'methods': [m for m in dir(page_class) if not m.startswith('_')]
                }
                
            except Exception as e:
                results[page_object] = {
                    'exists': False,
                    'error': str(e)
                }
        
        return results
    
    def validate_test_files(self) -> Dict[str, Any]:
        """Validate test files for common issues."""
        test_files = [
            'tests/testCase/test_jobs_page.py',
            'tests/testCase/test_candidates_page.py',
            'tests/test_main_workflow.py'
        ]
        
        results = {}
        
        for test_file in test_files:
            try:
                file_path = os.path.join(tests_root, test_file)
                if os.path.exists(file_path):
                    with open(file_path, 'r') as f:
                        content = f.read()
                    
                    # Check for common issues
                    issues = []
                    
                    # Check for validate_and_fill_field usage
                    if 'validate_and_fill_field' in content:
                        lines = content.split('\n')
                        usage_lines = [i+1 for i, line in enumerate(lines) if 'validate_and_fill_field' in line]
                        issues.append({
                            'type': 'validate_and_fill_field_usage',
                            'lines': usage_lines,
                            'count': len(usage_lines)
                        })
                    
                    # Check for SeleniumHelpers import
                    if 'from utils import SeleniumHelpers' in content:
                        issues.append({
                            'type': 'selenium_helpers_import',
                            'status': 'found'
                        })
                    
                    results[test_file] = {
                        'exists': True,
                        'size': len(content),
                        'lines': len(content.split('\n')),
                        'issues': issues
                    }
                else:
                    results[test_file] = {
                        'exists': False,
                        'error': 'File not found'
                    }
                    
            except Exception as e:
                results[test_file] = {
                    'exists': True,
                    'error': str(e)
                }
        
        return results
    
    def validate_imports(self) -> Dict[str, Any]:
        """Validate critical imports."""
        critical_imports = [
            'selenium.webdriver.common.by.By',
            'selenium.webdriver.common.keys.Keys',
            'selenium.webdriver.support.ui.WebDriverWait',
            'selenium.webdriver.support.expected_conditions',
            'utils.SeleniumHelpers',
            'utils.SmartWait',
            'page_objects.login_page.LoginPage'
        ]
        
        results = {}
        
        for import_path in critical_imports:
            try:
                if '.' in import_path:
                    module_path, class_name = import_path.rsplit('.', 1)
                    module = importlib.import_module(module_path)
                    if hasattr(module, class_name):
                        results[import_path] = {'status': 'success', 'available': True}
                    else:
                        results[import_path] = {'status': 'error', 'error': f'{class_name} not found in {module_path}'}
                else:
                    importlib.import_module(import_path)
                    results[import_path] = {'status': 'success', 'available': True}
                    
            except ImportError as e:
                results[import_path] = {'status': 'error', 'error': str(e)}
            except Exception as e:
                results[import_path] = {'status': 'error', 'error': f'Unexpected error: {e}'}
        
        return results
    
    def run_full_validation(self) -> Dict[str, Any]:
        """Run complete validation suite."""
        print("🔍 Running test environment validation...")
        
        validation_results = {
            'selenium_helpers': self.validate_selenium_helpers(),
            'page_objects': self.validate_page_objects(),
            'test_files': self.validate_test_files(),
            'imports': self.validate_imports(),
            'summary': {
                'errors': [],
                'warnings': [],
                'success': True
            }
        }
        
        # Analyze results and generate summary
        self._analyze_results(validation_results)
        
        return validation_results
    
    def _analyze_results(self, results: Dict[str, Any]):
        """Analyze validation results and generate summary."""
        errors = []
        warnings = []
        
        # Check SeleniumHelpers
        selenium_results = results['selenium_helpers']
        if not selenium_results.get('class_exists', False):
            errors.append("SeleniumHelpers class not found or not importable")
        elif selenium_results.get('missing_methods'):
            errors.append(f"SeleniumHelpers missing methods: {selenium_results['missing_methods']}")
        
        # Check imports
        import_results = results['imports']
        failed_imports = [imp for imp, result in import_results.items() if result['status'] != 'success']
        if failed_imports:
            errors.extend([f"Import failed: {imp}" for imp in failed_imports])
        
        # Check test files
        test_results = results['test_files']
        missing_files = [file for file, result in test_results.items() if not result.get('exists', False)]
        if missing_files:
            warnings.extend([f"Test file not found: {file}" for file in missing_files])
        
        results['summary']['errors'] = errors
        results['summary']['warnings'] = warnings
        results['summary']['success'] = len(errors) == 0
    
    def print_validation_report(self, results: Dict[str, Any]):
        """Print a formatted validation report."""
        print("\n" + "="*60)
        print("🔬 TEST ENVIRONMENT VALIDATION REPORT")
        print("="*60)
        
        # Summary
        summary = results['summary']
        if summary['success']:
            print("✅ VALIDATION PASSED - Environment is ready for testing")
        else:
            print("❌ VALIDATION FAILED - Issues found that need resolution")
        
        # Errors
        if summary['errors']:
            print(f"\n🚨 ERRORS ({len(summary['errors'])}):")
            for i, error in enumerate(summary['errors'], 1):
                print(f"  {i}. {error}")
        
        # Warnings  
        if summary['warnings']:
            print(f"\n⚠️  WARNINGS ({len(summary['warnings'])}):")
            for i, warning in enumerate(summary['warnings'], 1):
                print(f"  {i}. {warning}")
        
        # SeleniumHelpers details
        print(f"\n🔧 SELENIUM HELPERS ANALYSIS:")
        selenium_results = results['selenium_helpers']
        if selenium_results.get('class_exists', False):
            print(f"  ✅ Class exists and instantiable")
            
            methods = selenium_results.get('methods', {})
            print(f"  📋 Method Status:")
            for method_name, method_info in methods.items():
                if method_info.get('exists', False):
                    print(f"    ✅ {method_name}: Available")
                else:
                    print(f"    ❌ {method_name}: Missing")
            
            if selenium_results.get('extra_methods'):
                print(f"  ℹ️  Additional methods: {', '.join(selenium_results['extra_methods'][:5])}...")
        else:
            print(f"  ❌ Class not found or not importable")
            if 'error' in selenium_results:
                print(f"     Error: {selenium_results['error']}")
        
        # Import status
        print(f"\n📦 IMPORT STATUS:")
        import_results = results['imports']
        for import_path, result in import_results.items():
            status = "✅" if result['status'] == 'success' else "❌"
            print(f"  {status} {import_path}")
            if result['status'] != 'success':
                print(f"      Error: {result['error']}")
        
        print("\n" + "="*60)


def validate_environment():
    """Main validation function."""
    validator = TestEnvironmentValidator()
    results = validator.run_full_validation()
    validator.print_validation_report(results)
    return results


if __name__ == "__main__":
    # Run validation when script is executed directly
    results = validate_environment()
    
    # Exit with error code if validation failed
    if not results['summary']['success']:
        sys.exit(1)
    else:
        print("\n🎉 Environment validation completed successfully!")
        sys.exit(0)