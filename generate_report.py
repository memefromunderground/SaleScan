from app import db
import argparse

def generate_report(days=7):
    # Get sales report from database
    sales_data = db.get_sales_report(days)
    
    if not sales_data:
        print(f"No sales data found for the last {days} days")
        return
        
    # Print report
    print("\n=== Sales Report ===")
    print(f"Period: Last {days} days")
    print("\nProduct Performance:")
    print("-" * 60)
    print(f"{'Product Name':<30} {'Sales Count':>10} {'Total Revenue':>15}")
    print("-" * 60)
    
    total_sales = 0
    total_revenue = 0
    
    for sale in sales_data:
        print(f"{sale['name']:<30} {sale['sales_count']:>10} {sale['total_revenue']:>15.2f}")
        total_sales += sale['sales_count']
        total_revenue += float(sale['total_revenue'])
    
    print("-" * 60)
    print(f"{'TOTAL':<30} {total_sales:>10} {total_revenue:>15.2f}")
        
    if not data:
            print(f"No sales data found for the last {days} days")
            return
        
        # Convert to DataFrame for analysis
        df = pd.DataFrame(data)
        
        # Daily sales
        daily_sales = df.groupby(df['timestamp'].dt.date).agg({
            'product_id': 'count',
            'price': 'sum'
        }).rename(columns={
            'product_id': 'number_of_sales',
            'price': 'total_revenue'
        })
        
        # Product popularity
        product_stats = df.groupby('product_name').agg({
            'product_id': 'count',
            'price': 'sum'
        }).rename(columns={
            'product_id': 'units_sold',
            'price': 'total_revenue'
        }).sort_values('units_sold', ascending=False)
        
        # Print report
        print("\n=== Sales Report ===")
        print(f"Period: {start_date.date()} to {end_date.date()}")
        print("\nDaily Sales Summary:")
        print(daily_sales)
        print("\nProduct Performance:")
        print(product_stats)
        print("\nTotal Revenue:", df['price'].sum())
        print("Total Units Sold:", len(df))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate sales report')
    parser.add_argument('--days', type=int, default=7, help='Number of days to analyze')
    
    args = parser.parse_args()
    generate_report(args.days)
