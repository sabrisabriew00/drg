'use client';
import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import api from '@/lib/api';
import { TaxSummary, TaxDeadline } from '@/lib/types';
import { formatCurrency, formatDate } from '@/lib/utils';
import { Calendar } from 'lucide-react';

export default function TaxPage() {
  const qc = useQueryClient();
  const currentYear = new Date().getFullYear();
  const [year, setYear] = useState(String(currentYear));
  const [seeding, setSeeding] = useState(false);

  const { data: summary, isLoading: summaryLoading } = useQuery<TaxSummary>({
    queryKey: ['tax', 'summary', year],
    queryFn: async () => (await api.get(`/tax/summary?year=${year}`)).data,
  });

  const { data: deadlines, isLoading: deadlinesLoading } = useQuery<TaxDeadline[]>({
    queryKey: ['tax', 'deadlines'],
    queryFn: async () => (await api.get('/tax/deadlines')).data,
  });

  const handleSeedDeadlines = async () => {
    setSeeding(true);
    try {
      await api.post('/tax/seed-us-deadlines');
      qc.invalidateQueries({ queryKey: ['tax', 'deadlines'] });
    } finally {
      setSeeding(false);
    }
  };

  const deadlineColor = (days: number) =>
    days <= 7 ? 'text-red-600 bg-red-50' : days <= 30 ? 'text-orange-600 bg-orange-50' : 'text-green-600 bg-green-50';

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <Select value={year} onValueChange={setYear}>
          <SelectTrigger className="w-32">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {[currentYear - 1, currentYear, currentYear + 1].map(y => (
              <SelectItem key={y} value={String(y)}>{y}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {summaryLoading && <p className="text-sm text-slate-500">Loading tax summary...</p>}
      {summary && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[
            { label: 'Gross Income', value: summary.gross_income, color: 'text-green-600' },
            { label: 'Total Deductions', value: summary.total_deductions, color: 'text-blue-600' },
            { label: 'Net Taxable Income', value: summary.net_taxable_income, color: 'text-slate-800' },
            { label: 'Estimated Tax', value: summary.estimated_tax, color: 'text-red-500' },
            { label: 'Quarterly Estimate', value: summary.quarterly_estimate, color: 'text-orange-500' },
          ].map(item => (
            <Card key={item.label}>
              <CardContent className="p-4">
                <p className="text-sm text-slate-500">{item.label}</p>
                <p className={`text-xl font-bold ${item.color}`}>{formatCurrency(item.value)}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {summary?.deductions_breakdown && summary.deductions_breakdown.length > 0 && (
        <Card>
          <CardHeader><CardTitle className="text-base">Deductions Breakdown</CardTitle></CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Category</TableHead>
                  <TableHead className="text-right">Amount</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {summary.deductions_breakdown.map((d, i) => (
                  <TableRow key={i}>
                    <TableCell>{d.category}</TableCell>
                    <TableCell className="text-right font-medium">{formatCurrency(d.amount)}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className="text-base">Tax Deadlines</CardTitle>
            <Button variant="outline" size="sm" onClick={handleSeedDeadlines} disabled={seeding}>
              <Calendar className="h-4 w-4 mr-2" />
              {seeding ? 'Seeding...' : 'Seed US Deadlines'}
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {deadlinesLoading && <p className="text-sm text-slate-500">Loading deadlines...</p>}
          {deadlines && deadlines.length === 0 && (
            <p className="text-sm text-slate-500">No deadlines found. Click "Seed US Deadlines" to add standard deadlines.</p>
          )}
          <div className="space-y-3">
            {deadlines?.map(d => (
              <div key={d.id} className="flex items-center justify-between p-3 rounded-lg border">
                <div>
                  <p className="text-sm font-medium">{d.name}</p>
                  <p className="text-xs text-slate-500">{d.tax_type} · Due {formatDate(d.deadline_date)}</p>
                  {d.description && <p className="text-xs text-slate-400 mt-0.5">{d.description}</p>}
                </div>
                <span className={`text-xs font-semibold px-2 py-1 rounded-full ${deadlineColor(d.days_remaining)}`}>
                  {d.days_remaining > 0 ? `${d.days_remaining} days` : 'Overdue'}
                </span>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
