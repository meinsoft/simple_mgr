import argparse
from cart import Cart
from exporter import get_exporter
from importer import get_importer
from utils import find_logger
import pprint

logger = find_logger(__name__)

def process(source: Cart, target: Cart):
    importer = get_importer(cart=source)
    source_data = importer.start()

    logger.info("Source data count %s", len(source_data))

    for i, product in enumerate(source_data):
        print(f"\nProduct #{i}")
        pprint.pprint(vars(product))

    exporter = get_exporter(source_data, cart=target)
    number_of_entity_count = exporter.start()
    logger.info("Number of the entities migrated %s", number_of_entity_count)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Migration tool')
    parser.add_argument('--source_url', required=True, help='Source shop URL')
    parser.add_argument('--source_token', required=True, help='Source access token')
    parser.add_argument('--target_url', required=True, help='Target shop URL')
    parser.add_argument('--target_token', required=True, help='Target access token')
    
    args = parser.parse_args()
    
    source_cart = Cart(args.source_url, args.source_token)
    target_cart = Cart(args.target_url, args.target_token)
    
    process(source_cart, target_cart)