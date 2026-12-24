import { useCallback, useEffect, useRef, useState } from 'react'
import { Alert, Button, Card, DatePicker, Input, Space, Table, Typography, message } from 'antd'
import { FileExcelOutlined, ReloadOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import api, { getApiErrorMessage } from '../../api/client'
import { downloadWorkbookXLS } from '../../utils/exportXls'

const { RangePicker } = DatePicker
const { Search } = Input
const { Text } = Typography
const initialRange = () => [dayjs('2025-01-01'), dayjs()]
const money = value => `Rp ${Number(value || 0).toLocaleString('id-ID', { maximumFractionDigits: 2 })}`

const exportColumns = [
  { key: 'no_invoice', label: 'No Invoice' },
  { key: 'nama_customer', label: 'Nama Customer' },
  { key: 'nilai_faktur', label: 'Nilai Faktur', type: 'currency' },
  { key: 'tanggal_so', label: 'Tanggal SO', type: 'date' },
  { key: 'tanggal_do', label: 'Tanggal DO', type: 'date' },
  { key: 'tanggal_do_disetujui', label: 'Tanggal DO Disetujui', type: 'date' },
  { key: 'tanggal_invoice', label: 'Tanggal Invoice', type: 'date' },
  { key: 'tanggal_terima_invoice', label: 'Tanggal Terima Invoice', type: 'date' },
  { key: 'top', label: 'TOP' },
  { key: 'tanggal_jatuh_tempo', label: 'Jatuh Tempo', type: 'date' },
  { key: 'tanggal_payment', label: 'Tanggal Payment', type: 'date' },
  { key: 'total_payment', label: 'Total Payment', type: 'currency' },
].map(column => ({ ...column, label: column.label, type: column.type }))

export default function FlowCustomer() {
  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(false)
  const [exporting, setExporting] = useState(false)
  const [savingId, setSavingId] = useState(null)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  const [range, setRange] = useState(initialRange)
  const filters = useRef({ search: '', range: initialRange() })
  const [pagination, setPagination] = useState({ current: 1, pageSize: 20, total: 0 })

  const fetchRows = useCallback(async (page = 1, pageSize = 20, active = filters.current) => {
    setLoading(true)
    setError('')
    try {
      const params = { offset: (page - 1) * pageSize, limit: pageSize }
      if (active.search) params.search = active.search
      if (active.range?.[0]) params.date_from = active.range[0].format('YYYY-MM-DD')
      if (active.range?.[1]) params.date_to = active.range[1].format('YYYY-MM-DD')
      const response = await api.get('/api/flow-customer', { params })
      setRows(response.data.data || [])
      setPagination({ current: page, pageSize, total: Number(response.data.total || 0) })
    } catch (e) {
      const detail = getApiErrorMessage(e, 'Gagal memuat Flow Customer')
      setError(detail)
      message.error(detail)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { fetchRows() }, [fetchRows])

  const applyFilters = next => {
    filters.current = { ...filters.current, ...next }
    setSearch(filters.current.search)
    setRange(filters.current.range)
    fetchRows(1, pagination.pageSize, filters.current)
  }

  const saveManualDates = async (record, field, value) => {
    const values = {
      do_approved_date: record.tanggal_do_disetujui || '',
      invoice_received_date: record.tanggal_terima_invoice_manual || '',
      [field]: value || '',
    }
    setSavingId(record.arinvoice_id)
    try {
      await api.put(`/api/flow-customer/${record.arinvoice_id}`, values)
      message.success('Tanggal Flow Customer berhasil disimpan')
      fetchRows(pagination.current, pagination.pageSize)
    } catch (e) {
      message.error(getApiErrorMessage(e, 'Gagal menyimpan tanggal Flow Customer'))
    } finally {
      setSavingId(null)
    }
  }

  const handleExport = async () => {
    setExporting(true)
    try {
      const allRows = []
      const active = filters.current
      const params = { offset: 0, limit: 500 }
      if (active.search) params.search = active.search
      if (active.range?.[0]) params.date_from = active.range[0].format('YYYY-MM-DD')
      if (active.range?.[1]) params.date_to = active.range[1].format('YYYY-MM-DD')
      const first = await api.get('/api/flow-customer', { params })
      const total = Number(first.data.total || 0)
      allRows.push(...(first.data.data || []))
      for (let offset = allRows.length; offset < total; offset += 500) {
        const response = await api.get('/api/flow-customer', { params: { ...params, offset } })
        allRows.push(...(response.data.data || []))
      }
      if (!allRows.length) return message.info('Tidak ada data untuk diekspor pada filter ini.')
      downloadWorkbookXLS([{ name: 'Flow Customer', columns: exportColumns, rows: allRows }], 'FlowCustomer')
      message.success(`${allRows.length.toLocaleString('id-ID')} baris berhasil diekspor.`)
    } catch (e) {
      message.error(getApiErrorMessage(e, 'Gagal mengekspor Flow Customer'))
    } finally {
      setExporting(false)
    }
  }

  const columns = exportColumns.map(column => {
    const editableDate = column.key === 'tanggal_terima_invoice'
    return {
      title: column.label,
      dataIndex: column.key,
      key: column.key,
      width: column.type === 'currency' ? 155 : column.key === 'nama_customer' ? 230 : 165,
      align: column.type === 'currency' ? 'right' : 'left',
      render: (value, record) => {
        if (editableDate) {
          const manualValue = column.key === 'tanggal_do_disetujui'
            ? record.tanggal_do_disetujui
            : record.tanggal_terima_invoice_manual
          return <DatePicker
            size="small"
            value={manualValue ? dayjs(manualValue) : null}
            format="DD/MM/YYYY"
            allowClear
            disabled={savingId === record.arinvoice_id}
            placeholder={column.key === 'tanggal_terima_invoice' ? (value ? dayjs(value).format('DD/MM/YYYY') : 'Pilih tanggal') : 'Pilih tanggal'}
            onChange={date => saveManualDates(record, column.key === 'tanggal_do_disetujui' ? 'do_approved_date' : 'invoice_received_date', date?.format('YYYY-MM-DD') || '')}
          />
        }
        if (column.type === 'currency') return money(value)
        if (column.type === 'date') return value ? dayjs(value).format('DD/MM/YYYY') : '-'
        return value || '-'
      },
    }
  })

  return <Card
    title="Flow Customer"
    extra={<Space wrap>
      <RangePicker value={range} format="DD/MM/YYYY" onChange={value => applyFilters({ range: value || [null, null] })} />
      <Search
        placeholder="Cari invoice atau customer..."
        allowClear
        value={search}
        onChange={event => { setSearch(event.target.value); if (!event.target.value) applyFilters({ search: '' }) }}
        onSearch={value => applyFilters({ search: value })}
        style={{ width: 245 }}
      />
      <Button icon={<ReloadOutlined />} onClick={() => applyFilters({ range: initialRange(), search: '' })}>Reset</Button>
      <Button type="primary" icon={<FileExcelOutlined />} onClick={handleExport} loading={exporting}>Export XLS</Button>
    </Space>}
  >
    <Text type="secondary" style={{ display: 'block', marginBottom: 12 }}>
      Tanggal DO disetujui dan tanggal terima invoice dapat diisi manual. Jika tanggal terima invoice kosong, tanggal faktur digunakan untuk menghitung jatuh tempo.
    </Text>
    {error && <Alert type="error" showIcon message="Data Flow Customer gagal dimuat" description={error} style={{ marginBottom: 12 }} />}
    <Table
      rowKey="arinvoice_id"
      columns={columns}
      dataSource={rows}
      loading={loading}
      size="small"
      scroll={{ x: 1900, y: 'calc(100vh - 310px)' }}
      pagination={{ ...pagination, showSizeChanger: true, pageSizeOptions: ['20', '50', '100'], showTotal: total => `${total.toLocaleString('id-ID')} invoice` }}
      onChange={pager => fetchRows(pager.current, pager.pageSize)}
      locale={{ emptyText: 'Tidak ada invoice pada periode ini' }}
    />
  </Card>
}
