def test_project_structure():
    from pathlib import Path
    assert Path("gateway/main.py").exists()
    assert Path("services/order/main.py").exists()
    assert Path("frontend/src/App.jsx").exists()
