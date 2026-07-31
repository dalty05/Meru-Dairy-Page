from app import app, db
from models import DashboardComponent
from services.component_service import ComponentService

def check_super_admin_components():
    """Check what components super admin can see"""
    with app.app_context():
      
        
        # Get all components
        all_components = DashboardComponent.query.filter_by(is_active=True).all()
        
        # Get super admin components from service
        super_admin_keys = ComponentService.SUPER_ADMIN_COMPONENTS
        
        # Check which components are missing from super admin list
        all_keys = [c.key for c in all_components]
        missing = [k for k in all_keys if k not in super_admin_keys]
        
        for key in missing:
            comp = DashboardComponent.query.filter_by(key=key).first()
        
        # Check which components in super admin list don't exist
        not_found = [k for k in super_admin_keys if k not in all_keys]
        if not_found:
            print(f"\n  Components in super admin list but not in database ({len(not_found)}):")
            for key in not_found:
                print(f"  - {key}")
        
        # Show final super admin components
        print("\n  SUPER ADMIN COMPONENTS:")
        for key in sorted(super_admin_keys):
            comp = DashboardComponent.query.filter_by(key=key).first()
            if comp:
                print(f"    {key} ({comp.label})")
            else:
                print(f"    {key} (NOT FOUND)")
        

if __name__ == '__main__':
    check_super_admin_components()