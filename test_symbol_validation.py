"""
Test script for symbol validation endpoint.
Tests the automatic normalization of symbols with dots to dashes.
"""
import requests
import json

API_URL = "http://localhost:8000/api/symbol-config/validate"

def test_symbol(symbol):
    """Test a symbol validation."""
    print(f"\n{'='*60}")
    print(f"Testing symbol: {symbol}")
    print(f"{'='*60}")
    
    try:
        response = requests.get(f"{API_URL}/{symbol}")
        result = response.json()
        
        print(json.dumps(result, indent=2))
        
        if result.get('valid'):
            print(f"\n✅ Valid: {result['symbol']}")
            if result.get('normalized'):
                print(f"   Note: Normalized from {result['original_symbol']} to {result['symbol']}")
            print(f"   Company: {result['name']}")
            print(f"   Type: {result['type']}")
        else:
            print(f"\n❌ Invalid: {result.get('error', 'Unknown error')}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    print("\nSymbol Validation Test Suite")
    print("Testing automatic dot-to-dash normalization")
    
    # Test symbols with dots (should be normalized to dashes)
    test_symbol("BRK.B")
    
    # Test symbols already with dashes (should pass through)
    test_symbol("BRK-B")
    
    # Test regular symbols (no change)
    test_symbol("AAPL")
    test_symbol("MSFT")
    
    # Test invalid symbols
    test_symbol("INVALID123456789")  # Too long
    test_symbol("ABC@")  # Invalid character
    
    print("\n" + "="*60)
    print("Test suite completed")
    print("="*60)
