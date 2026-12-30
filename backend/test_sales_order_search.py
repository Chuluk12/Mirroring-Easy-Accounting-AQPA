"""Regression checks without starting the server or background services."""
import ast
from pathlib import Path
import re
import unittest
from types import SimpleNamespace


def load_helpers():
    source = Path(__file__).with_name('server.py')
    tree = ast.parse(source.read_text(encoding='utf-8-sig'))
    names = {'_so_where_clause', '_so_shipping_address', '_build_so_rows', '_so_net_dpp_amount'}
    namespace = {'re': re}
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(source), 'exec'), namespace)
    return namespace


class SalesOrderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.helpers = load_helpers()

    def test_long_so_search_has_explicit_parameter_width(self):
        sql, params = self.helpers['_so_where_clause'](' AI-PP-262551 ', '2026-09-01', '2026-09-30', '')
        self.assertIn('CAST(? AS VARCHAR(255))', sql)
        self.assertEqual(params[:6], ['AI-PP-262551'] * 6)
        self.assertEqual(sql.count('?'), len(params))
        self.assertEqual(params[-2:], ['2026-09-01', '2026-09-30'])

    def test_non_gte_category_search(self):
        _, params = self.helpers['_so_where_clause']('NON GTE', '', '', '')
        self.assertEqual(params[-1], 'non gte')

    def test_so_and_customer_po_filters_use_bound_parameters(self):
        where, params = self.helpers['_so_where_clause'](
            '', '2026-12-01', '2026-12-30', '',
            sales_order_numbers=['SO-1', 'SO-2'], customer_purchase_order_numbers=['CPO-1'],
        )
        self.assertIn('so.SONO IN (?, ?)', where)
        self.assertIn('so.PONO IN (?)', where)
        self.assertEqual(params, ['2026-12-01', '2026-12-30', 'SO-1', 'SO-2', 'CPO-1'])
        base = self.helpers['_so_where_clause']('', '', '', '')
        empty = self.helpers['_so_where_clause']('', '', '', '', sales_order_numbers=[], customer_purchase_order_numbers=[])
        self.assertEqual(base, empty)

    def test_getter_applies_number_filters_to_list_and_count(self):
        source = Path(__file__).with_name('server.py')
        tree = ast.parse(source.read_text(encoding='utf-8-sig'))
        getter = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == '_get_penjualan_so_data')
        class Cursor:
            def __init__(self): self.calls = []
            def execute(self, sql, params): self.calls.append((sql, params))
            def fetchall(self): return []
            def fetchone(self): return (0, 0)
        cur = Cursor()
        con = SimpleNamespace(cursor=lambda: cur, close=lambda: None)
        ns = dict(self.helpers, fdb=SimpleNamespace(connect=lambda **_: con), DB_CONFIG={},
                  _so_line_closed_expr=lambda _: '0', _so_select_sql=lambda _: 'so.SONO',
                  _SO_FROM='FROM SO so', _get_so_delivery_map=lambda *_: {},
                  _build_so_rows=lambda *_: [], get_sales_order_holds=lambda *_args, **_kwargs: {})
        exec(compile(ast.Module(body=[getter], type_ignores=[]), str(source), 'exec'), ns)
        ns['_get_penjualan_so_data']({'date_from': '2026-12-01', 'date_to': '2026-12-30',
                                      'sales_order_numbers': ['SO-1'], 'customer_purchase_order_numbers': ['CPO-1']})
        self.assertEqual(len(cur.calls), 2)
        for sql, params in cur.calls:
            self.assertIn('so.SONO IN (?)', sql)
            self.assertIn('so.PONO IN (?)', sql)
            self.assertEqual(params[-4:], ['2026-12-01', '2026-12-30', 'SO-1', 'CPO-1'])

    def test_shipping_address_excludes_phone_preserves_street_numbers(self):
        address = self.helpers['_so_shipping_address']([
            'PAMAPERSADA NUSANTARA', 'WAREHOUSE PAMA\nJL. RAYA NAROGONG KM.23.8',
            '021-8249-1313', 'BOGOR 16820', 'Telp: +62 812 3456 7890',
        ])
        self.assertEqual(address, 'PAMAPERSADA NUSANTARA\nWAREHOUSE PAMA\nJL. RAYA NAROGONG KM.23.8\nBOGOR 16820')

    def test_row_mapping_includes_all_address_fields(self):
        row = [None] * 34
        row[15] = 'CUSTOMER'
        row[30:34] = ['STREET 23', '021-8249-1313', 'BOGOR', '16820']
        result = self.helpers['_build_so_rows']([row])[0]
        self.assertEqual(result['shipto'], 'CUSTOMER\nSTREET 23\nBOGOR\n16820')

    def test_row_mapping_includes_sales_invoice_fields(self):
        row = [None] * 34
        row[27] = 1
        row[8] = 'ITEM-1'
        result = self.helpers['_build_so_rows']([row], {
            (1, 'ITEM-1'): {
                'no_pengiriman': 'INV-001',
                'tgl_pengiriman': '2026-12-28',
            },
        })[0]
        self.assertEqual(result['no_invoice_penjualan'], 'INV-001')
        self.assertEqual(result['tgl_invoice_penjualan'], '2026-12-28')


if __name__ == '__main__':
    unittest.main()
