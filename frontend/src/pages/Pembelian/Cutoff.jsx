import { useCallback, useEffect, useMemo, useState } from 'react'
import { Button, Card, Col, DatePicker, Input, Row, Space, Statistic, Table, Tabs, Tag, Typography, message } from 'antd'
import { DatabaseOutlined, DollarOutlined, FileExcelOutlined, FileTextOutlined, InboxOutlined, ReloadOutlined, SearchOutlined, ShoppingCartOutlined, TruckOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import { useLocation } from 'react-router-dom'
import api from '../../api/client'
import { downloadWorkbookXLS } from '../../utils/exportXls'

const { RangePicker } = DatePicker
const { Text } = Typography
const CUTOFF_END = dayjs('2026-11-30')
const DEFAULT_RANGE = [dayjs('2000-12-01'), CUTOFF_END]

const showDate = value => value ? dayjs(value).format('DD/MM/YYYY') : '-'
const money = value => new Intl.NumberFormat('id-ID', { maximumFractionDigits: 2 }).format(Number(value || 0))
const tagColor = status => ({
  Menunggu: 'orange',
  Diproses: 'blue',
  Diterima: 'green',
  Ditutup: 'default',
  'Belum Lunas': 'orange',
  'Jatuh Tempo': 'red',
}[status] || 'default')

const statusColumn = {
  title: 'Status', dataIndex: 'status', key: 'status', width: 110, fixed: 'right',
  render: value => <Tag color={tagColor(value)}>{value || '-'}</Tag>,
}

const prColumns = [
  { title: 'No Permintaan', dataIndex: 'no_permintaan', key: 'no_permintaan', width: 150, fixed: 'left' },
  { title: 'Tgl Permintaan', dataIndex: 'tgl_permintaan', key: 'tgl_permintaan', width: 120, render: showDate },
  { title: 'No Barang', dataIndex: 'no_barang', key: 'no_barang', width: 160 },
  { title: 'Deskripsi Barang', dataIndex: 'deskripsi_barang', key: 'deskripsi_barang', width: 280, ellipsis: true },
  ...['desc1', 'desc2', 'desc3', 'desc4'].map((key, i) => ({ title: `Desc ${i + 1}`, dataIndex: key, key, width: 130, ellipsis: true })),
  { title: 'Qty', dataIndex: 'qty', key: 'qty', width: 90, align: 'right', render: money },
  { title: 'UOM', dataIndex: 'uom', key: 'uom', width: 80 },
  { title: 'Target Receive', dataIndex: 'target_receive', key: 'target_receive', width: 125, render: showDate },
  { title: 'SO No', dataIndex: 'so_no', key: 'so_no', width: 150 },
  { title: 'Reference', dataIndex: 'reference', key: 'reference', width: 160 },
  { title: 'Departemen', dataIndex: 'departemen', key: 'departemen', width: 140 },
  { title: 'Proyek', dataIndex: 'proyek', key: 'proyek', width: 180 },
  { title: 'Deskripsi Transaksi', dataIndex: 'deskripsi_transaksi', key: 'deskripsi_transaksi', width: 260, ellipsis: true },
  { title: 'PO Terkait', dataIndex: 'no_po_terkait', key: 'no_po_terkait', width: 190, ellipsis: true },
  { title: 'Penerimaan Menunggu', dataIndex: 'penerimaan_menunggu', key: 'penerimaan_menunggu', width: 220, ellipsis: true },
  statusColumn,
]

const poColumns = [
  { title: 'No PO', dataIndex: 'no_po', key: 'no_po', width: 150, fixed: 'left' },
  { title: 'Tgl PO', dataIndex: 'tgl_po', key: 'tgl_po', width: 115, render: showDate },
  { title: 'Pemasok', dataIndex: 'pemasok', key: 'pemasok', width: 230, ellipsis: true },
  { title: 'No Barang', dataIndex: 'no_barang', key: 'no_barang', width: 160 },
  { title: 'Deskripsi Barang', dataIndex: 'deskripsi_barang', key: 'deskripsi_barang', width: 270, ellipsis: true },
  ...['desc1', 'desc2', 'desc3', 'desc4', 'desc5'].map((key, i) => ({ title: `Desc ${i + 1}`, dataIndex: key, key, width: 120, ellipsis: true })),
  { title: 'Qty', dataIndex: 'qty', key: 'qty', width: 85, align: 'right', render: money },
  { title: 'UOM', dataIndex: 'uom', key: 'uom', width: 75 },
  { title: 'Price', dataIndex: 'price', key: 'price', width: 125, align: 'right', render: money },
  { title: 'Jumlah Disc', dataIndex: 'jumlah_disc', key: 'jumlah_disc', width: 130, align: 'right', render: money },
  { title: 'Pajak 1', dataIndex: 'jumlah_pajak1', key: 'jumlah_pajak1', width: 125, align: 'right', render: money },
  { title: 'Pajak 2', dataIndex: 'jumlah_pajak2', key: 'jumlah_pajak2', width: 125, align: 'right', render: money },
  { title: 'Add Cost', dataIndex: 'add_cost', key: 'add_cost', width: 120, align: 'right', render: money },
  { title: 'Grand Total', dataIndex: 'jumlah_grand_total', key: 'jumlah_grand_total', width: 140, align: 'right', render: money },
  { title: 'PR No', dataIndex: 'pr_no', key: 'pr_no', width: 140 },
  { title: 'PO No (AI-PP)', dataIndex: 'po_no_ai_pp', key: 'po_no_ai_pp', width: 150 },
  { title: 'Purchaser', dataIndex: 'purchaser', key: 'purchaser', width: 160 },
  { title: 'Departemen', dataIndex: 'departemen', key: 'departemen', width: 135 },
  { title: 'Proyek', dataIndex: 'proyek', key: 'proyek', width: 160 },
  { title: 'Delivery Time', dataIndex: 'delivery_time', key: 'delivery_time', width: 120, render: showDate },
  { title: 'Payment Term', dataIndex: 'payment_term', key: 'payment_term', width: 130 },
  { title: 'Delivery Term', dataIndex: 'delivery_term', key: 'delivery_term', width: 120 },
  { title: 'Deskripsi Transaksi', dataIndex: 'deskripsi_transaksi', key: 'deskripsi_transaksi', width: 230, ellipsis: true },
  { title: 'Penerimaan Menunggu', dataIndex: 'penerimaan_menunggu', key: 'penerimaan_menunggu', width: 220, ellipsis: true },
  statusColumn,
]

const receiptColumns = [
  { title: 'No Penerimaan', dataIndex: 'no_penerimaan', key: 'no_penerimaan', width: 150, fixed: 'left' },
  { title: 'Tgl Penerimaan', dataIndex: 'tgl_penerimaan', key: 'tgl_penerimaan', width: 125, render: showDate },
  { title: 'No Formulir', dataIndex: 'no_formulir', key: 'no_formulir', width: 150 },
  { title: 'No Pemasok', dataIndex: 'no_pemasok', key: 'no_pemasok', width: 125 },
  { title: 'Pemasok', dataIndex: 'pemasok', key: 'pemasok', width: 230, ellipsis: true },
  { title: 'Deskripsi Transaksi', dataIndex: 'deskripsi_transaksi', key: 'deskripsi_transaksi', width: 260, ellipsis: true },
  { title: 'Kode Barang', dataIndex: 'no_barang', key: 'no_barang', width: 160 },
  { title: 'Deskripsi Barang', dataIndex: 'deskripsi_barang', key: 'deskripsi_barang', width: 280, ellipsis: true },
  { title: 'Qty', dataIndex: 'qty', key: 'qty', width: 90, align: 'right', render: money },
  { title: 'UOM', dataIndex: 'uom', key: 'uom', width: 80 },
  { title: 'No PO', dataIndex: 'no_po', key: 'no_po', width: 145 },
  { title: 'PR No', dataIndex: 'no_permintaan', key: 'no_permintaan', width: 145 },
  { title: 'Departemen', dataIndex: 'departemen', key: 'departemen', width: 135 },
  { title: 'Proyek', dataIndex: 'proyek', key: 'proyek', width: 160 },
  { title: 'Gudang', dataIndex: 'gudang', key: 'gudang', width: 120 },
  { title: 'Target Received', dataIndex: 'target_received', key: 'target_received', width: 125, render: showDate },
  { title: 'Kirim Melalui', dataIndex: 'kirim_melalui', key: 'kirim_melalui', width: 120 },
  { title: 'Syarat', dataIndex: 'syarat', key: 'syarat', width: 120 },
  { title: 'Nilai Tukar', dataIndex: 'nilai_tukar', key: 'nilai_tukar', width: 110, align: 'right', render: money },
  statusColumn,
]

const unpaidInvoiceColumns = [
  { title: 'No Faktur', dataIndex: 'no_faktur', key: 'no_faktur', width: 170, fixed: 'left' },
  { title: 'Tgl Faktur', dataIndex: 'tgl_faktur', key: 'tgl_faktur', width: 120, render: showDate },
  { title: 'No Pemasok', dataIndex: 'no_pemasok', key: 'no_pemasok', width: 130 },
  { title: 'Nama Pemasok', dataIndex: 'nama_pemasok', key: 'nama_pemasok', width: 230, ellipsis: true },
  { title: 'No PO', dataIndex: 'no_po', key: 'no_po', width: 150 },
  { title: 'Nilai Faktur', dataIndex: 'nilai_faktur', key: 'nilai_faktur', width: 140, align: 'right', render: money },
  { title: 'Uang Muka', dataIndex: 'uang_muka', key: 'uang_muka', width: 130, align: 'right', render: money },
  { title: 'Nilai Terbayar', dataIndex: 'nilai_terbayar', key: 'nilai_terbayar', width: 140, align: 'right', render: money },
  { title: 'Sisa Hutang', dataIndex: 'terhutang', key: 'terhutang', width: 145, align: 'right', render: money },
  { title: 'Jatuh Tempo', dataIndex: 'jatuh_tempo', key: 'jatuh_tempo', width: 125, render: showDate },
  { title: 'Deskripsi', dataIndex: 'deskripsi', key: 'deskripsi', width: 250, ellipsis: true },
  statusColumn,
]

const unpaidReceivableColumns = [
  { title: 'No Faktur', dataIndex: 'no_faktur', key: 'no_faktur', width: 170, fixed: 'left' },
  { title: 'Tgl Faktur', dataIndex: 'tgl_faktur', key: 'tgl_faktur', width: 120, render: showDate },
  { title: 'No Pelanggan', dataIndex: 'no_pelanggan', key: 'no_pelanggan', width: 135 },
  { title: 'Nama Pelanggan', dataIndex: 'nama_pelanggan', key: 'nama_pelanggan', width: 230, ellipsis: true },
  { title: 'No PO', dataIndex: 'no_po', key: 'no_po', width: 160 },
  { title: 'No Pengiriman', dataIndex: 'no_pengiriman', key: 'no_pengiriman', width: 155 },
  { title: 'No Pesanan', dataIndex: 'no_pesanan', key: 'no_pesanan', width: 150 },
  { title: 'Nilai Faktur', dataIndex: 'nilai_faktur', key: 'nilai_faktur', width: 145, align: 'right', render: money },
  { title: 'Uang Muka', dataIndex: 'uang_muka', key: 'uang_muka', width: 130, align: 'right', render: money },
  { title: 'Nilai Terbayar', dataIndex: 'nilai_terbayar', key: 'nilai_terbayar', width: 145, align: 'right', render: money },
  { title: 'Sisa Piutang', dataIndex: 'terhutang', key: 'terhutang', width: 145, align: 'right', render: money },
  { title: 'Jatuh Tempo', dataIndex: 'jatuh_tempo', key: 'jatuh_tempo', width: 125, render: showDate },
  { title: 'Deskripsi', dataIndex: 'deskripsi', key: 'deskripsi', width: 250, ellipsis: true },
  statusColumn,
]

const salesOrderColumns = [
  { title: 'No Pesanan', dataIndex: 'no_so', key: 'no_so', width: 150, fixed: 'left' },
  { title: 'Tgl Pesanan', dataIndex: 'tgl_so', key: 'tgl_so', width: 120, render: showDate },
  { title: 'No Pelanggan', dataIndex: 'no_pelanggan', key: 'no_pelanggan', width: 135 },
  { title: 'Nama Pelanggan', dataIndex: 'nama_pelanggan', key: 'nama_pelanggan', width: 220, ellipsis: true },
  { title: 'No PO', dataIndex: 'no_po_customer', key: 'no_po_customer', width: 150 },
  { title: 'No Barang', dataIndex: 'no_barang', key: 'no_barang', width: 150 },
  { title: 'Deskripsi Barang', dataIndex: 'deskripsi_barang', key: 'deskripsi_barang', width: 260, ellipsis: true },
  ...['desc1', 'desc2', 'desc3', 'desc4', 'desc5', 'desc6'].map((key, i) => ({ title: `Deskripsi ${i + 1}`, dataIndex: key, key, width: 125, ellipsis: true })),
  { title: 'Qty', dataIndex: 'qty', key: 'qty', width: 90, align: 'right', render: money },
  { title: 'Satuan', dataIndex: 'uom', key: 'uom', width: 85 },
  { title: 'Harga Satuan', dataIndex: 'unit_price', key: 'unit_price', width: 130, align: 'right', render: money },
  { title: 'Diskon %', dataIndex: 'disc_pct', key: 'disc_pct', width: 100, align: 'right', render: money },
  { title: 'Pajak', dataIndex: 'ppn_amount', key: 'ppn_amount', width: 125, align: 'right', render: money },
  { title: 'Jumlah', dataIndex: 'amount', key: 'amount', width: 140, align: 'right', render: money },
  { title: 'Purchasing', dataIndex: 'purchasing', key: 'purchasing', width: 130 },
  { title: 'Departemen', dataIndex: 'departemen', key: 'departemen', width: 135 },
  { title: 'Proyek', dataIndex: 'proyek', key: 'proyek', width: 150 },
  { title: 'Tgl Kirim', dataIndex: 'tgl_kirim', key: 'tgl_kirim', width: 120, render: showDate },
  { title: 'Syarat Pembayaran', dataIndex: 'syarat_pembayaran', key: 'syarat_pembayaran', width: 145 },
  { title: 'Kirim Melalui', dataIndex: 'kirim_melalui', key: 'kirim_melalui', width: 130 },
  { title: 'Penjual', dataIndex: 'penjual', key: 'penjual', width: 160 },
  { title: 'Deskripsi Transaksi', dataIndex: 'deskripsi_transaksi', key: 'deskripsi_transaksi', width: 230, ellipsis: true },
  { title: 'No Pengiriman Menunggu', dataIndex: 'no_pengiriman_menunggu', key: 'no_pengiriman_menunggu', width: 200, ellipsis: true },
  statusColumn,
]

const deliveryColumns = [
  { title: 'No Pengiriman', dataIndex: 'no_pengiriman', key: 'no_pengiriman', width: 150, fixed: 'left' },
  { title: 'Tanggal Pengiriman', dataIndex: 'tgl_pengiriman', key: 'tgl_pengiriman', width: 135, render: showDate },
  { title: 'No PO', dataIndex: 'no_po_customer', key: 'no_po_customer', width: 150 },
  { title: 'No Pelanggan', dataIndex: 'no_pelanggan', key: 'no_pelanggan', width: 135 },
  { title: 'Nama Pelanggan', dataIndex: 'nama_pelanggan', key: 'nama_pelanggan', width: 220, ellipsis: true },
  { title: 'Kode Barang', dataIndex: 'no_barang', key: 'no_barang', width: 150 },
  { title: 'Deskripsi Barang', dataIndex: 'deskripsi_barang', key: 'deskripsi_barang', width: 260, ellipsis: true },
  ...['desc1', 'desc2', 'desc3', 'desc4', 'desc5'].map((key, i) => ({ title: `Deskripsi ${i + 1}`, dataIndex: key, key, width: 125, ellipsis: true })),
  { title: 'Qty', dataIndex: 'qty', key: 'qty', width: 90, align: 'right', render: money },
  { title: 'UOM', dataIndex: 'uom', key: 'uom', width: 85 },
  { title: 'PO Date', dataIndex: 'tgl_po', key: 'tgl_po', width: 120, render: showDate },
  { title: 'No Pesanan', dataIndex: 'no_so', key: 'no_so', width: 150 },
  { title: 'Departemen', dataIndex: 'departemen', key: 'departemen', width: 135 },
  { title: 'Proyek', dataIndex: 'proyek', key: 'proyek', width: 150 },
  { title: 'Warehouse', dataIndex: 'gudang', key: 'gudang', width: 125 },
  { title: 'Deskripsi Transaksi', dataIndex: 'deskripsi_transaksi', key: 'deskripsi_transaksi', width: 230, ellipsis: true },
  statusColumn,
]

const exportColumns = columns => columns
  .filter(column => column.dataIndex)
  .map(column => ({ key: column.dataIndex, label: column.title, type: /tgl_|target_|delivery_time/.test(column.dataIndex) ? 'date' : undefined }))

const inventoryColumns = [
  { title: 'No Barang', dataIndex: 'no_barang', key: 'no_barang', width: 170, fixed: 'left' },
  { title: 'Deskripsi 1', dataIndex: 'deskripsi1', key: 'deskripsi1', width: 280, ellipsis: true },
  { title: 'Deskripsi 2', dataIndex: 'deskripsi2', key: 'deskripsi2', width: 240, ellipsis: true },
  { title: 'Satuan', dataIndex: 'satuan', key: 'satuan', width: 90 },
  { title: 'No Faktur Masuk', dataIndex: 'no_faktur', key: 'no_faktur', width: 180 },
  { title: 'Tanggal Masuk', dataIndex: 'tgl_masuk', key: 'tgl_masuk', width: 125, render: showDate },
  { title: 'Qty Stok FIFO', dataIndex: 'qty_fifo', key: 'qty_fifo', width: 125, align: 'right', render: money },
  { title: 'Biaya FIFO / Unit', dataIndex: 'biaya_fifo', key: 'biaya_fifo', width: 145, align: 'right', render: money },
  { title: 'Nilai Stok FIFO', dataIndex: 'nilai_fifo', key: 'nilai_fifo', width: 145, align: 'right', render: money },
  { title: 'Tipe Transaksi', dataIndex: 'tipe_transaksi', key: 'tipe_transaksi', width: 120 },
  { title: 'Keterangan Sumber', dataIndex: 'keterangan_sumber', key: 'keterangan_sumber', width: 320, ellipsis: true },
  { title: 'ItemHist ID', dataIndex: 'itemhist_id', key: 'itemhist_id', width: 120, align: 'right' },
]

export default function Cutoff() {
  const { pathname } = useLocation()
  const activeSection = pathname.split('/').pop()
  const [range, setRange] = useState(DEFAULT_RANGE)
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [data, setData] = useState({ permintaan: [], pesanan: [], penerimaan: [], faktur_belum_lunas: [], pesanan_penjualan: [], pengiriman: [], piutang_belum_lunas: [], persediaan: [] })
  const [summary, setSummary] = useState({})
  const [inventorySummary, setInventorySummary] = useState({})
  const [loading, setLoading] = useState(false)
  const [activePurchaseTab, setActivePurchaseTab] = useState('permintaan')
  const [activeSalesTab, setActiveSalesTab] = useState('pesanan_penjualan')

  const fetchData = useCallback(async (nextRange = range) => {
    setLoading(true)
    try {
      const params = { date_to: CUTOFF_END.format('YYYY-MM-DD') }
      if (nextRange?.[0]) params.date_from = nextRange[0].format('YYYY-MM-DD')
      if (nextRange?.[1]) params.date_to = nextRange[1].isAfter(CUTOFF_END, 'day') ? CUTOFF_END.format('YYYY-MM-DD') : nextRange[1].format('YYYY-MM-DD')
      const [response, inventoryResponse] = await Promise.all([
        api.get('/api/cutoff/pembelian', { params }),
        api.get('/api/cutoff/persediaan', { params: { date_to: params.date_to } }),
      ])
      setData({ ...(response.data?.data || {}), persediaan: inventoryResponse.data?.data || [] })
      setSummary(response.data?.summary || {})
      setInventorySummary(inventoryResponse.data?.summary || {})
    } catch (error) {
      const detail = error.response?.data?.error
      message.error(detail
        ? `Gagal memuat data cutoff: ${detail}`
        : (error.response?.data?.message || 'Gagal memuat data cutoff.'))
      setData({ permintaan: [], pesanan: [], penerimaan: [], faktur_belum_lunas: [], pesanan_penjualan: [], pengiriman: [], piutang_belum_lunas: [], persediaan: [] })
      setSummary({})
      setInventorySummary({})
    } finally {
      setLoading(false)
    }
  }, [range])

  useEffect(() => { fetchData(DEFAULT_RANGE, '') }, [])

  const visibleData = useMemo(() => Object.fromEntries(
    Object.entries(data).map(([key, rows]) => [key, search
      ? rows.filter(row => Object.values(row).some(value => String(value ?? '').toLowerCase().includes(search.toLowerCase())))
      : rows,
    ]),
  ), [data, search])
  const handleSearch = () => {
    setSearch(searchInput.trim())
    fetchData(range)
  }
  const reset = () => {
    setRange(DEFAULT_RANGE)
    setSearchInput('')
    setSearch('')
    fetchData(DEFAULT_RANGE)
  }
  const exportAll = () => {
    const sheets = [
      { name: 'Permintaan Pembelian', columns: exportColumns(prColumns), rows: visibleData.permintaan },
      { name: 'Pesanan Pembelian', columns: exportColumns(poColumns), rows: visibleData.pesanan },
      { name: 'Penerimaan Menunggu', columns: exportColumns(receiptColumns), rows: visibleData.penerimaan },
      { name: 'Hutang Belum Lunas', columns: exportColumns(unpaidInvoiceColumns), rows: visibleData.faktur_belum_lunas },
      { name: 'Pesanan Penjualan', columns: exportColumns(salesOrderColumns), rows: visibleData.pesanan_penjualan },
      { name: 'Pengiriman Menunggu', columns: exportColumns(deliveryColumns), rows: visibleData.pengiriman },
      { name: 'Piutang Belum Lunas', columns: exportColumns(unpaidReceivableColumns), rows: visibleData.piutang_belum_lunas },
      { name: 'Persediaan FIFO', columns: exportColumns(inventoryColumns), rows: visibleData.persediaan },
    ]
    downloadWorkbookXLS(sheets, 'Data_Cutoff')
  }

  const tableProps = { loading, size: 'small', pagination: { defaultPageSize: 50, showSizeChanger: true, pageSizeOptions: [20, 50, 100, 200], showTotal: total => `${total} baris barang` } }
  const purchaseTabs = [
    { key: 'permintaan', label: <Space><FileTextOutlined />Permintaan Pembelian ({visibleData.permintaan.length})</Space>, children: <Table {...tableProps} rowKey={(row, index) => `${row.no_permintaan}-${row.no_barang}-${row.target_receive}-${index}`} columns={prColumns} dataSource={visibleData.permintaan} scroll={{ x: 2500, y: 'calc(100vh - 450px)' }} /> },
    { key: 'pesanan', label: <Space><ShoppingCartOutlined />Pesanan Pembelian ({visibleData.pesanan.length})</Space>, children: <Table {...tableProps} rowKey={(row, index) => `${row.no_po}-${row.no_barang}-${index}`} columns={poColumns} dataSource={visibleData.pesanan} scroll={{ x: 3300, y: 'calc(100vh - 450px)' }} /> },
    { key: 'penerimaan', label: <Space><InboxOutlined />Penerimaan Menunggu ({visibleData.penerimaan.length})</Space>, children: <Table {...tableProps} rowKey={(row, index) => `${row.no_penerimaan}-${row.no_barang}-${index}`} columns={receiptColumns} dataSource={visibleData.penerimaan} scroll={{ x: 2600, y: 'calc(100vh - 450px)' }} /> },
    { key: 'faktur_belum_lunas', label: <Space><DollarOutlined />Hutang Belum Lunas ({visibleData.faktur_belum_lunas.length})</Space>, children: <Table {...tableProps} rowKey={(row, index) => `${row.no_faktur}-${index}`} columns={unpaidInvoiceColumns} dataSource={visibleData.faktur_belum_lunas} scroll={{ x: 1900, y: 'calc(100vh - 450px)' }} /> },
  ]
  const salesTabs = [
    { key: 'pesanan_penjualan', label: <Space><ShoppingCartOutlined />Pesanan Penjualan ({visibleData.pesanan_penjualan.length})</Space>, children: <Table {...tableProps} rowKey={(row, index) => `${row.no_so}-${row.no_barang}-${index}`} columns={salesOrderColumns} dataSource={visibleData.pesanan_penjualan} scroll={{ x: 3700, y: 'calc(100vh - 450px)' }} /> },
    { key: 'pengiriman', label: <Space><TruckOutlined />Pengiriman Menunggu ({visibleData.pengiriman.length})</Space>, children: <Table {...tableProps} rowKey={(row, index) => `${row.no_pengiriman}-${row.no_barang}-${index}`} columns={deliveryColumns} dataSource={visibleData.pengiriman} scroll={{ x: 2800, y: 'calc(100vh - 450px)' }} /> },
    { key: 'piutang_belum_lunas', label: <Space><DollarOutlined />Piutang Belum Lunas ({visibleData.piutang_belum_lunas.length})</Space>, children: <Table {...tableProps} rowKey={(row, index) => `${row.no_faktur}-${index}`} columns={unpaidReceivableColumns} dataSource={visibleData.piutang_belum_lunas} scroll={{ x: 2200, y: 'calc(100vh - 450px)' }} /> },
  ]

  return (
    <div style={{ padding: 16 }}>
      <Card
        title={<Space><InboxOutlined style={{ color: '#087ff5' }} /><span>Cutoff {activeSection === 'penjualan' ? 'Penjualan' : activeSection === 'persediaan' ? 'Persediaan' : 'Pembelian'}</span></Space>}
        extra={<Button type="primary" icon={<FileExcelOutlined />} onClick={exportAll}>Export XLS</Button>}
        style={{ borderRadius: 12, boxShadow: '0 8px 28px rgba(23, 43, 77, 0.08)' }}
      >
        <Space wrap style={{ marginBottom: 14 }}>
          <RangePicker value={range} format="DD/MM/YYYY" onChange={value => setRange(value || [])} allowClear />
          <Input
            value={searchInput}
            onChange={event => { setSearchInput(event.target.value); if (!event.target.value) setSearch('') }}
            onPressEnter={handleSearch}
            placeholder="Cari nomor transaksi, barang, pelanggan, pemasok..."
            style={{ width: 320 }}
            allowClear
          />
          <Button type="primary" icon={<SearchOutlined />} onClick={handleSearch}>Cari</Button>
          <Button icon={<ReloadOutlined />} onClick={reset}>Reset</Button>
          <Text type="secondary">Data dibatasi sampai 30/11/2026</Text>
        </Space>
        {activeSection === 'pembelian' && <>
                <Text type="secondary">PR dan PO yang berelasi dengan penerimaan Menunggu tetap ditampilkan, termasuk dokumen yang sudah ditutup.</Text>
                <Row gutter={[12, 12]} style={{ marginTop: 14, marginBottom: 14 }}>
                  <Col xs={24} sm={12} lg={6}><Card size="small"><Statistic title="Permintaan terkait" value={summary.permintaan ?? 0} prefix={<FileTextOutlined />} /></Card></Col>
                  <Col xs={24} sm={12} lg={6}><Card size="small"><Statistic title="Pesanan terkait" value={summary.pesanan ?? 0} prefix={<ShoppingCartOutlined />} /></Card></Col>
                  <Col xs={24} sm={12} lg={6}><Card size="small"><Statistic title="Penerimaan Menunggu" value={summary.penerimaan ?? 0} prefix={<InboxOutlined />} /></Card></Col>
                  <Col xs={24} sm={12} lg={6}><Card size="small"><Statistic title="Hutang Belum Lunas" value={money(summary.total_hutang_belum_lunas)} prefix="Rp" /></Card></Col>
                </Row>
                <Tabs activeKey={activePurchaseTab} onChange={setActivePurchaseTab} items={purchaseTabs} />
        </>}
        {activeSection === 'penjualan' && <>
                <Text type="secondary">Pesanan yang Menunggu dan pesanan yang berkaitan dengan pengiriman Menunggu.</Text>
                <Row gutter={[12, 12]} style={{ marginTop: 14, marginBottom: 14 }}>
                  <Col xs={24} sm={8}><Card size="small"><Statistic title="Pesanan Penjualan" value={summary.pesanan_penjualan_detail ?? 0} prefix={<ShoppingCartOutlined />} /></Card></Col>
                  <Col xs={24} sm={8}><Card size="small"><Statistic title="Pengiriman Menunggu" value={summary.pengiriman_detail ?? 0} prefix={<TruckOutlined />} /></Card></Col>
                  <Col xs={24} sm={8}><Card size="small"><Statistic title="Total Piutang Belum Lunas" value={money(summary.total_piutang_belum_lunas)} prefix="Rp" /></Card></Col>
                </Row>
                <Tabs activeKey={activeSalesTab} onChange={setActiveSalesTab} items={salesTabs} />
        </>}
        {activeSection === 'persediaan' && <>
                <Text type="secondary">Stok yang masih tersedia per 30/11/2026, ditampilkan per lapisan FIFO. Barang yang memiliki beberapa biaya masuk tetap dipisah per biaya.</Text>
                <Row gutter={[12, 12]} style={{ marginTop: 14, marginBottom: 14 }}>
                  <Col xs={12} md={6}><Card size="small"><Statistic title="Barang Bersaldo" value={inventorySummary.barang ?? 0} prefix={<DatabaseOutlined />} /></Card></Col>
                  <Col xs={12} md={6}><Card size="small"><Statistic title="Lapisan FIFO" value={inventorySummary.lapisan_fifo ?? 0} /></Card></Col>
                  <Col xs={12} md={6}><Card size="small"><Statistic title="Qty Stok FIFO" value={inventorySummary.qty_fifo ?? 0} /></Card></Col>
                  <Col xs={12} md={6}><Card size="small"><Statistic title="Nilai Stok FIFO" value={money(inventorySummary.nilai_fifo)} prefix="Rp" /></Card></Col>
                </Row>
                <Table {...tableProps} rowKey={(row, index) => `${row.no_barang}-${row.itemhist_id}-${index}`} columns={inventoryColumns} dataSource={visibleData.persediaan} scroll={{ x: 2050, y: 'calc(100vh - 450px)' }} />
        </>}
      </Card>
    </div>
  )
}
