'use client';
import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import api from '@/lib/api';
import { PLReport, BalanceSheetReport, CashFlowReport } from '@/lib/types';
import { formatCurrency, formatPercent } from '@/lib/utils';
import { Download, Printer } from 'lucide-react';

function DateRangePicker({ start, end, onStartChange, onEndChange }: {
  start: string; end: string;
  onStartChange: (v: string) => void;
  onEndChange: (v: string) => void;
}) {
  return (
    <div className="flex gap-2 items-center">
      <Input type="date" value={start} onChange={e => onStartChange(e.target.value)} className="w-40" />
      <span className="text-slate-400">to</span>
      <Input type="date" value={end} onChange={e => onEndChange(e.target.value)} className="w-40" />
    </div>
  );
}

function PLTab() {
  const now = new Date();
  const [start, setStart] = useState(`${now.getFullYear()}-01-01`);
  const [end, setEnd] = useState(now.toISOString().slice(0, 10));

  const { data, isLoading } = useQuery<PLReport>({
    queryKey: ['reports', 'pl', start, end],
    queryFn: async () => (await api.get(`/reports/profit-loss?start_date=${start}&end_date=${end}`)).data,
    enabled: !!start && !!end,
  });

  const handleExportCSV = () => {
    if (!data) return;
    const rows = [
      ['Type', 'Category', 'Amount'],
      ...data.revenue.breakdown.map(r => ['Revenue', r.category, r.amount]),
      ...data.expenses.breakdown.map(e => ['Expense', e.category, e.amount]),
      ['Summary', 'Net Income', data.net_income],
    ];
    const csv = rows.map(r => r.join(',')).join('\n');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a'); a.href = url; a.download = 'pl-report.csv'; a.click();
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <DateRangePicker start={start} end={end} onStartChange={setStart} onEndChange={setEnd} />
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={() => window.print()}><Printer className="h-4 w-4 mr-1" /> PDF</Button>
          <Button variant="outline" size="sm" onClick={handleExportCSV}><Download className="h-4 w-4 mr-1" /> Excel</Button>
        </div>
      </div>
      {isLoading && <p className="text-sm text-slate-500">Loading...</p>}
      {data && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Card>
            <CardHeader><CardTitle className="text-base text-green-600">Revenue</CardTitle></CardHeader>
            <CardContent>
              <Table>
                <TableBody>
                  {data.revenue.breakdown.map((r, i) => (
                    <TableRow key={i}>
                      <TableCell>{r.category}</TableCell>
                      <TableCell className="text-right font-medium text-green-600">{formatCurrency(r.amount)}</TableCell>
                    </TableRow>
                  ))}
                  <TableRow className="border-t-2 font-semibold">
                    <TableCell>Total Revenue</TableCell>
                    <TableCell className="text-right text-green-600">{formatCurrency(data.revenue.total)}</TableCell>
                  </TableRow>
                </TableBody>
              </Table>
            </CardContent>
          </Card>
          <Card>
            <CardHeader><CardTitle className="text-base text-red-500">Expenses</CardTitle></CardHeader>
            <CardContent>
              <Table>
                <TableBody>
                  {data.expenses.breakdown.map((e, i) => (
                    <TableRow key={i}>
                      <TableCell>{e.category}</TableCell>
                      <TableCell className="text-right font-medium text-red-500">{formatCurrency(e.amount)}</TableCell>
                    </TableRow>
                  ))}
                  <TableRow className="border-t-2 font-semibold">
                    <TableCell>Total Expenses</TableCell>
                    <TableCell className="text-right text-red-500">{formatCurrency(data.expenses.total)}</TableCell>
                  </TableRow>
                </TableBody>
              </Table>
            </CardContent>
          </Card>
          <Card className="md:col-span-2">
            <CardContent className="p-6">
              <div className="flex gap-8">
                <div>
                  <p className="text-sm text-slate-500">Net Income</p>
                  <p className={`text-2xl font-bold ${data.net_income >= 0 ? 'text-green-600' : 'text-red-500'}`}>
                    {formatCurrency(data.net_income)}
                  </p>
                </div>
                <div>
                  <p className="text-sm text-slate-500">Profit Margin</p>
                  <p className="text-2xl font-bold text-blue-600">{formatPercent(data.profit_margin)}</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}

function BalanceSheetTab() {
  const { data, isLoading } = useQuery<BalanceSheetReport>({
    queryKey: ['reports', 'balance-sheet'],
    queryFn: async () => (await api.get('/reports/balance-sheet')).data,
  });

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Button variant="outline" size="sm" onClick={() => window.print()}><Printer className="h-4 w-4 mr-1" /> PDF</Button>
      </div>
      {isLoading && <p className="text-sm text-slate-500">Loading...</p>}
      {data && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[
            { label: 'Assets', color: 'text-blue-600', items: data.assets?.breakdown ?? [], total: data.assets?.total ?? 0 },
            { label: 'Liabilities', color: 'text-red-500', items: data.liabilities?.breakdown ?? [], total: data.liabilities?.total ?? 0 },
            { label: 'Equity', color: 'text-green-600', items: data.equity?.breakdown ?? [], total: data.equity?.total ?? 0 },
          ].map(section => (
            <Card key={section.label}>
              <CardHeader><CardTitle className={`text-base ${section.color}`}>{section.label}</CardTitle></CardHeader>
              <CardContent>
                <Table>
                  <TableBody>
                    {section.items.map((item, i) => (
                      <TableRow key={i}>
                        <TableCell>{item.category}</TableCell>
                        <TableCell className="text-right">{formatCurrency(item.amount)}</TableCell>
                      </TableRow>
                    ))}
                    <TableRow className="border-t-2 font-semibold">
                      <TableCell>Total</TableCell>
                      <TableCell className={`text-right ${section.color}`}>{formatCurrency(section.total)}</TableCell>
                    </TableRow>
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

function CashFlowTab() {
  const now = new Date();
  const [start, setStart] = useState(`${now.getFullYear()}-01-01`);
  const [end, setEnd] = useState(now.toISOString().slice(0, 10));

  const { data, isLoading } = useQuery<CashFlowReport>({
    queryKey: ['reports', 'cash-flow', start, end],
    queryFn: async () => (await api.get(`/reports/cash-flow?start_date=${start}&end_date=${end}`)).data,
    enabled: !!start && !!end,
  });

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <DateRangePicker start={start} end={end} onStartChange={setStart} onEndChange={setEnd} />
        <Button variant="outline" size="sm" onClick={() => window.print()}><Printer className="h-4 w-4 mr-1" /> PDF</Button>
      </div>
      {isLoading && <p className="text-sm text-slate-500">Loading...</p>}
      {data && (
        <div className="space-y-6">
          <div className="grid grid-cols-3 gap-4">
            {[
              { label: 'Total Inflow', value: data.total_inflow, color: 'text-green-600' },
              { label: 'Total Outflow', value: data.total_outflow, color: 'text-red-500' },
              { label: 'Net Cash Flow', value: data.net_cash_flow, color: data.net_cash_flow >= 0 ? 'text-green-600' : 'text-red-500' },
            ].map(s => (
              <Card key={s.label}>
                <CardContent className="p-4">
                  <p className="text-sm text-slate-500">{s.label}</p>
                  <p className={`text-xl font-bold ${s.color}`}>{formatCurrency(s.value)}</p>
                </CardContent>
              </Card>
            ))}
          </div>
          <Card>
            <CardHeader><CardTitle className="text-base">Monthly Cash Flow</CardTitle></CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={200}>
                <LineChart data={data.monthly_breakdown}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                  <YAxis tick={{ fontSize: 12 }} tickFormatter={v => `$${(v/1000).toFixed(0)}k`} />
                  <Tooltip formatter={(v: number) => [`$${v.toLocaleString()}`, '']} />
                  <Line type="monotone" dataKey="net" stroke="#10b981" strokeWidth={2} dot={{ r: 3 }} />
                </LineChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-0">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Month</TableHead>
                    <TableHead>Income</TableHead>
                    <TableHead>Expenses</TableHead>
                    <TableHead>Net</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {data.monthly_breakdown.map((m, i) => (
                    <TableRow key={i}>
                      <TableCell>{m.month}</TableCell>
                      <TableCell className="text-green-600">{formatCurrency(m.income)}</TableCell>
                      <TableCell className="text-red-500">{formatCurrency(m.expense)}</TableCell>
                      <TableCell className={m.net >= 0 ? 'text-green-600 font-medium' : 'text-red-500 font-medium'}>
                        {formatCurrency(m.net)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}

export default function ReportsPage() {
  return (
    <div className="space-y-6">
      <Tabs defaultValue="pl">
        <TabsList>
          <TabsTrigger value="pl">P&amp;L</TabsTrigger>
          <TabsTrigger value="balance">Balance Sheet</TabsTrigger>
          <TabsTrigger value="cashflow">Cash Flow</TabsTrigger>
        </TabsList>
        <TabsContent value="pl" className="mt-4"><PLTab /></TabsContent>
        <TabsContent value="balance" className="mt-4"><BalanceSheetTab /></TabsContent>
        <TabsContent value="cashflow" className="mt-4"><CashFlowTab /></TabsContent>
      </Tabs>
    </div>
  );
}
