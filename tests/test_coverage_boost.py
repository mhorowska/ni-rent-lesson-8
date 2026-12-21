import pytest
import json
import tempfile
import os

from src.manager import Manager
from src.models import Parameters, ApartmentEvent, ApartmentSettlement


def test_load_additional_data():
    """Test loading apartment events data"""
    manager = Manager(Parameters())
    
    # Initially apartment_events should be empty
    assert len(manager.apartment_events) == 0
    
    # Load additional data
    manager.load_additional_data()
    
    # Now apartment_events should be loaded
    assert isinstance(manager.apartment_events, list)


def test_generate_apartment_events_report_invalid_apartment():
    """Test generating events report with invalid apartment key"""
    manager = Manager(Parameters())
    manager.load_additional_data()
    
    with pytest.raises(ValueError, match="Apartment key does not exist"):
        manager.generate_apartment_events_report('invalid-apartment-key')


def test_generate_apartment_events_report_valid():
    """Test generating events report with valid apartment key"""
    manager = Manager(Parameters())
    manager.load_additional_data()
    
    # Test with only unsolved events (default)
    events = manager.generate_apartment_events_report('apart-polanka', only_unsolved=True)
    assert isinstance(events, list)
    # All returned events should be unsolved
    for event in events:
        assert event.solved == False
        assert event.apartment == 'apart-polanka'
    
    # Test with all events (solved and unsolved)
    all_events = manager.generate_apartment_events_report('apart-polanka', only_unsolved=False)
    assert isinstance(all_events, list)
    # Should return more or equal events than only unsolved
    assert len(all_events) >= len(events)
    for event in all_events:
        assert event.apartment == 'apart-polanka'


def test_get_settlement_with_invalid_apartment():
    """Test getting settlement for non-existing apartment returns None"""
    manager = Manager(Parameters())
    
    settlement = manager.get_settlement('non-existing-apartment', 2025, 1)
    assert settlement is None


def test_get_settlement_with_no_costs():
    """Test getting settlement when get_apartment_costs returns None"""
    manager = Manager(Parameters())
    
    # For a valid apartment but with invalid costs scenario
    # This edge case is when total_cost is None (apartment doesn't exist in costs)
    settlement = manager.get_settlement('invalid-key', 2025, 1)
    assert settlement is None


def test_create_tenants_settlements_invalid_month():
    """Test creating tenant settlements with invalid month"""
    manager = Manager(Parameters())
    
    # Create a settlement with invalid month
    settlement = ApartmentSettlement(
        key='apart-polanka-2025-13',
        apartment='apart-polanka',
        month=13,  # Invalid month
        year=2025,
        total_due_pln=1000.0
    )
    
    with pytest.raises(ValueError, match="Month must be between 1 and 12"):
        manager.create_tenants_settlements(settlement)
    
    # Test with month = 0
    settlement.month = 0
    with pytest.raises(ValueError, match="Month must be between 1 and 12"):
        manager.create_tenants_settlements(settlement)


def test_create_tenants_settlements_invalid_apartment():
    """Test creating tenant settlements for non-existing apartment"""
    manager = Manager(Parameters())
    
    settlement = ApartmentSettlement(
        key='invalid-apart-2025-1',
        apartment='invalid-apartment-key',
        month=1,
        year=2025,
        total_due_pln=1000.0
    )
    
    result = manager.create_tenants_settlements(settlement)
    assert result is None


def test_has_any_bills_invalid_apartment():
    """Test has_any_bills with invalid apartment key"""
    manager = Manager(Parameters())
    
    with pytest.raises(ValueError, match="Apartment key does not exist"):
        manager.has_any_bills('invalid-apartment-key', 2025, 1)


def test_apartment_event_from_json_file():
    """Test loading ApartmentEvent from JSON file"""
    # Create a temporary JSON file with apartment events
    events_data = [
        {
            "date": "2025-01-15",
            "apartment": "apart-polanka",
            "amount_pln": 500.0,
            "tenant": "tenant-1",
            "description": "Broken window",
            "solved": False
        },
        {
            "date": "2025-02-20",
            "apartment": "apart-polanka",
            "description": "Water leak fixed",
            "solved": True
        }
    ]
    
    # Create temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as tmp_file:
        json.dump(events_data, tmp_file)
        tmp_file_path = tmp_file.name
    
    try:
        # Load events from file
        events = ApartmentEvent.from_json_file(tmp_file_path)
        
        assert isinstance(events, list)
        assert len(events) == 2
        
        # Check first event
        assert events[0].date == "2025-01-15"
        assert events[0].apartment == "apart-polanka"
        assert events[0].amount_pln == 500.0
        assert events[0].tenant == "tenant-1"
        assert events[0].description == "Broken window"
        assert events[0].solved == False
        
        # Check second event
        assert events[1].date == "2025-02-20"
        assert events[1].apartment == "apart-polanka"
        assert events[1].amount_pln is None
        assert events[1].tenant is None
        assert events[1].description == "Water leak fixed"
        assert events[1].solved == True
        
    finally:
        # Clean up temporary file
        os.unlink(tmp_file_path)


def test_get_debtors_edge_cases():
    """Test get_debtors with various edge cases"""
    manager = Manager(Parameters())
    
    # Test with invalid month
    with pytest.raises(ValueError, match="Month must be between 1 and 12"):
        manager.get_debtors('apart-polanka', 2025, 0)
    
    with pytest.raises(ValueError, match="Month must be between 1 and 12"):
        manager.get_debtors('apart-polanka', 2025, 13)


def test_has_any_bills_edge_cases():
    """Test has_any_bills with invalid month values"""
    manager = Manager(Parameters())
    
    # Test with month = 0
    with pytest.raises(ValueError, match="Month must be between 1 and 12"):
        manager.has_any_bills('apart-polanka', 2025, 0)
    
    # Test with month = 13
    with pytest.raises(ValueError, match="Month must be between 1 and 12"):
        manager.has_any_bills('apart-polanka', 2025, 13)
