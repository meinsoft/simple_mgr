import requests
from decimal import Decimal
from datetime import datetime
from typing import List

from cart import Cart
from product import (
    Product,
    Variant,
    Attribute,
    AttributePair,
    AttributeGroup,
    Stock,
    Image,
    Barcode,
    Weight,
    SpecificPrice,
    ManufacturerEntity,
    CategoryInfo,
)


class ShopifyImporter:
    def __init__(self, cart: Cart):
        shop_domain = cart.url.replace("http://", "").replace("https://", "")
        self.api_url = f"https://{shop_domain}/admin/api/2024-10/graphql.json"
        self.token = cart.token

    def start(self) -> List[Product]:
        raw_products = self._fetch_all_products()
        products: List[Product] = []

        for node in raw_products:
            product = self._map_product(node)
            products.append(product)

        return products

    def _fetch_all_products(self):
        all_products = []
        has_next_page = True
        cursor = None

        while has_next_page:
            query = """
            query GetProducts($cursor: String) {
              products(first: 50, after: $cursor) {
                edges {
                  node {
                    id
                    title
                    descriptionHtml
                    handle
                    status
                    productType
                    vendor
                    tags
                    createdAt
                    updatedAt
                    variants(first: 100) {
                      edges {
                        node {
                          id
                          title
                          price
                          sku
                          barcode
                          inventoryQuantity
                          selectedOptions {
                            name
                            value
                          }
                        }
                      }
                    }
                    images(first: 10) {
                      edges {
                        node {
                          url
                          altText
                        }
                      }
                    }
                  }
                  cursor
                }
                pageInfo {
                  hasNextPage
                }
              }
            }
            """
            variables = {"cursor": cursor} if cursor else {}

            response = requests.post(
                self.api_url,
                headers={
                    "Content-Type": "application/json",
                    "X-Shopify-Access-Token": self.token,
                },
                json={"query": query, "variables": variables},
                timeout=30,
            )

            data = response.json()
            if "errors" in data:
                raise Exception(data["errors"])

            edges = data["data"]["products"]["edges"]
            for edge in edges:
                all_products.append(edge["node"])

            has_next_page = data["data"]["products"]["pageInfo"]["hasNextPage"]
            if has_next_page and edges:
                cursor = edges[-1]["cursor"]

        return all_products

    def _map_product(self, node) -> Product:
        variants = self._map_variants(node)
        images = self._map_images(node)

        main_price = variants[0].price if variants else Decimal("0")
        main_sku = variants[0].sku if variants else None
        main_barcode = variants[0].barcode if variants else Barcode(upc=None, ean_13=None)
        total_stock_quantity = sum(v.stock.quantity or 0 for v in variants)
        stock = Stock(quantity=total_stock_quantity, out_of_stock_action=None)

        manufacturers = [ManufacturerEntity(id=None, name=node["vendor"], lang_id=None, description=None,
                                            short_description=None, meta_title=None, meta_description=None,
                                            created_date=None, updated_date=None, is_active=True)] if node.get("vendor") else []

        categories = [CategoryInfo(id=node["productType"], name=node["productType"], lang_id=None)] if node.get("productType") else []

        product = Product(
            id=node["id"],
            name=node["title"],
            description=node.get("descriptionHtml"),
            short_description=None,
            shop_id=None,
            lang_id=None,
            meta_title=node.get("title"),
            meta_description=None,
            link_rewrite=node.get("handle"),
            price=main_price,
            cost=Decimal("0"),
            is_active=node["status"] == "ACTIVE",
            is_virtual=False,
            images=images,
            sku=main_sku,
            variants=variants,
            manufacturers=manufacturers,
            categories=categories,
            specific_prices=[],
            tags=node.get("tags", []),
            is_taxable=True,
            stock=stock,
            created_date=datetime.fromisoformat(node["createdAt"].replace("Z", "+00:00")) if node.get("createdAt") else None,
            updated_date=datetime.fromisoformat(node["updatedAt"].replace("Z", "+00:00")) if node.get("updatedAt") else None,
            weight=Weight(value=None),
            barcode=main_barcode
        )

        return product

    def _map_variants(self, node) -> List[Variant]:
        variants = []

        for v in node.get("variants", {}).get("edges", []):
            v_node = v["node"]

            
            selected_options = [
                opt for opt in v_node.get("selectedOptions", [])
                if opt["value"] != "Default Title"
            ]


            if not selected_options:
                continue

            attribute_pairs = []
            for opt in selected_options:
                attribute = Attribute(
                    id=None,
                    name=opt["value"],
                    position=None,
                    lang_id=None
                )
                group = AttributeGroup(
                    id=None,
                    name=opt["name"],
                    lang_id=None,
                    attributes={}
                )
                pair = AttributePair(attribute=attribute, attribute_group=group)
                attribute_pairs.append(pair)

            stock = Stock(
                quantity=v_node.get("inventoryQuantity", 0),
                out_of_stock_action=None
            )

            barcode = Barcode(
                upc=None,
                ean_13=v_node.get("barcode")
            )

            variant = Variant(
                id=v_node["id"],
                price=Decimal(v_node.get("price", "0")),
                stock=stock,
                sku=v_node.get("sku"),
                specific_prices=[],
                images=[],
                attribute_pairs=attribute_pairs,
                barcode=barcode,
                weight=Weight(value=None)
            )

            variants.append(variant)

        return variants

    def _map_images(self, node) -> List[Image]:
        images = []
        for img in node.get("images", {}).get("edges", []):
            img_node = img["node"]
            images.append(
                Image(
                    id=None,
                    name=None,
                    position=None,
                    path=img_node["url"],
                    base64_attachment=None,
                    is_cover=False
                )
            )
        return images


def get_importer(cart: Cart) -> ShopifyImporter:
    return ShopifyImporter(cart)
