'use client';
import { useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { useTransactions } from '@/hooks/useTransactions';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog';
import { Label } from '@/components/ui/label';
import { Upload, RefreshCw } from 'lucide-react';
import { formatCurrency, formatDate } from '@/lib/utils';
import api from '@/lib/api';

export default function BookkeepingPage() {
  const queryClient = useQueryClient();
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [importOpen, setImportOpen] = useState(false);
  const [accountId, setAccountId] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [importing, setImporting] = useState(false);
  const [importError, setImportError] = useState('');
  const [importResult, setImportResult] = useState<{ imported: number; duplicates: number } | null>(null);

  const { data, isLoading, error } = useTransactions({
    start_date: startDate || undefined,
    end_date: endDate || undefined,
    page_size: 50,
  });

  const handleImport = async () => {
    if (!file) return;
    setImporting(true);
    setImportError('');
    setImportResult(null);
    try {
      const formData = new FormData();
      formData.append('file', file);
      if (accountId) formData.append('account_id', accountId);
      const res = await api.post('/bookkeeping/import-csv', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setImportResult(res.data);
      queryClient.invalidateQueries({ queryKey: ['transactions'] });
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } } };
      setImportError(err?.response?.data?.detail || 'Import failed');
    } finally {
      setImporting(false);
    }
  };

  const typeColor = (type: string) => {
    switch (type) {
      case 'income': return 'success';
      case 'expense': return 'destructive';
      case 'transfer': return 'secondary';
      default: return 'outline';
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex gap-3 items-center">
          <Input type="date" value={startDate} onChange={e => setStartDate(e.target.value)} className="w-40" />
          <span className="text-slate-400">to</span>
          <Input type="date" value={endDate} onChange={e => setEndDate(e.target.value)} className="w-40" />
          <Button variant="outline" size="sm" onClick={() => { setStartDate(''); setEndDate(''); }}>
            <RefreshCw className="h-4 w-4 mr-1" /> Reset
          </Button>
        </div>
        <Dialog open={importOpen} onOpenChange={setImportOpen}>
          <DialogTrigger asChild>
            <Button>
              <Upload className="h-4 w-4 mr-2" /> Import CSV
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Import Transactions (CSV)</DialogTitle>
            </DialogHeader>
            <div className="space-y-4">
              <div className="space-y-2">
                <Label>Account ID (optional)</Label>
                <Input placeholder="account UUID" value={accountId} onChange={e => setAccountId(e.target.value)} />
              </div>
              <div className="space-y-2">
                <Label>CSV File</Label>
                <Input type="file" accept=".csv" onChange={e => setFile(e.target.files?.[0] ?? null)} />
              </div>
              {importError && <p className="text-sm text-red-500">{importError}</p>}
              {importResult && (
                <p className="text-sm text-green-600">
                  Imported {importResult.imported} transactions, {importResult.duplicates} duplicates skipped.
                </p>
              )}
              <div className="flex gap-2 justify-end">
                <Button variant="outline" onClick={() => setImportOpen(false)}>Cancel</Button>
                <Button onClick={handleImport} disabled={!file || importing}>
                  {importing ? 'Importing...' : 'Import'}
                </Button>
              </div>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">
            Transactions {data ? `(${data.total ?? data.transactions?.length ?? 0})` : ''}
          </CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading && <p className="text-sm text-slate-500 py-4 text-center">Loading transactions...</p>}
          {error && <p className="text-sm text-red-500 py-4 text-center">Failed to load transactions</p>}
          {data && (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Date</TableHead>
                  <TableHead>Description</TableHead>
                  <TableHead>Amount</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>AI Suggestion</TableHead>
                  <TableHead>Flags</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {data.transactions?.map(tx => (
                  <TableRow
                    key={tx.id}
                    className={tx.is_suspicious ? 'bg-red-50' : tx.is_duplicate ? 'opacity-50' : ''}
                  >
                    <TableCell className="text-sm">{formatDate(tx.date)}</TableCell>
                    <TableCell className={`text-sm max-w-xs truncate ${tx.is_duplicate ? 'line-through' : ''}`}>
                      {tx.description || '—'}
                    </TableCell>
                    <TableCell className={`text-sm font-medium ${tx.transaction_type === 'income' ? 'text-green-600' : 'text-red-500'}`}>
                      {tx.transaction_type === 'income' ? '+' : '-'}{formatCurrency(Math.abs(tx.amount))}
                    </TableCell>
                    <TableCell>
                      <Badge variant={typeColor(tx.transaction_type) as 'success' | 'destructive' | 'secondary' | 'outline'}>
                        {tx.transaction_type}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-sm">{tx.status}</TableCell>
                    <TableCell className="text-sm text-slate-500">{tx.ai_category_suggestion || '—'}</TableCell>
                    <TableCell className="text-xs space-x-1">
                      {tx.is_suspicious && <Badge variant="destructive">Suspicious</Badge>}
                      {tx.is_duplicate && <Badge variant="secondary">Duplicate</Badge>}
                      {tx.is_tax_deductible && <Badge variant="success">Deductible</Badge>}
                    </TableCell>
                  </TableRow>
                ))}
                {data.transactions?.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={7} className="text-center text-slate-500 py-8">
                      No transactions found
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
