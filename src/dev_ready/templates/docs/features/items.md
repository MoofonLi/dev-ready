# Items

Each person keeps a list of items with a title and a description; it is the example that came with the template.

- **Opens at**: `/items`, signed in, by "Items" in the sidebar
- **Works when**: after "Add Item" and "Save", the page says "Item created successfully" and the list shows the title; "Edit Item" changes it, and "Delete Item" removes it. Without items it says "You don't have any items yet".

- **Watch out**: an administrator sees and changes the items of everybody, all others only their own. An item needs a title.

- **Code**: `backend/app/api/routes/items.py`, `frontend/src/components/Items/`
