# Inventory Tracking Script

A lightweight command-line inventory tracker using a local JSON database.

## Requirements

- Python 3.9+

## Usage

Run commands from this folder:

```powershell
python inventory_tracker.py <command> [options]
```

Use a custom data file with `--db` if needed:

```powershell
python inventory_tracker.py --db my_inventory.json list
```

## Commands

### Add an item

```powershell
python inventory_tracker.py add --sku A100 --name "Widget" --quantity 25 --reorder-level 10 --price 4.99 --category Tools
```

### Update item details

```powershell
python inventory_tracker.py update --sku A100 --price 5.49 --reorder-level 12
```

### Adjust stock up/down

```powershell
python inventory_tracker.py adjust --sku A100 --delta -3
```

### Get one item

```powershell
python inventory_tracker.py get --sku A100
```

### List all items

```powershell
python inventory_tracker.py list
```

### List low-stock items

```powershell
python inventory_tracker.py list --low-stock
```

### Remove an item

```powershell
python inventory_tracker.py remove --sku A100
```

## Notes

- Data is stored in `inventory_data.json` by default.
- Low stock means `quantity <= reorder_level`.
