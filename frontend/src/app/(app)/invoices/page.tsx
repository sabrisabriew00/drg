'use client';
import { useState } from 'react';
import Link from 'next/link';
import { useInvoices } from '@/hooks/useInvoices';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Plus } from 'lucide-react';
import { formatCurrency, formatDate } from '@/lib/utils';

const STATUS_TABS = ['all', 'draft', 'sent', 'paid', 'overdue'];

function statusVariant(status: string): 'success' | 'warning' | 'destructive' | 'secondary' | 'outline' {
  switch (status) {
    case 'paid': return 'success';
    case 'sent': return 'secondary';
    case 'overdue': return 'destructive';
    case 'draft': return 'outline';
    default: return 'outline';
  }
}

function InvoiceTable({ status }: { status?: string }) {
  const { data, isLoading, error } = useInvoices(status === 'all' ? undefined : status);

  if (isLoading) return <p className="text-sm text-slate-500 py-8 text-center">Loading invoices...</p>;
  if (error) return <p className="text-sm text-red-500 py-8 text-center">Failed to load invoices</p>;

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Invoice #</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Issue Date</TableHead>
          <TableHead>Due Date</TableHead>
          <TableHead>Total</TableHead>
          <TableHead>Paid</TableHead>
          <TableHead>Currency</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {data?.map(inv => (
          <TableRow key={inv.id}>
            <TableCell className="font-medium">{inv.invoice_number}</TableCell>
            <TableCell>
              <Badge variant={statusVariant(inv.status)}>{inv.status}</Badge>
            </TableCell>
            <TableCell className="text-sm">{formatDate(inv.issue_date)}</TableCell>
            <TableCell className="text-sm">{formatDate(inv.due_date)}</TableCell>
            <TableCell className="font-medium">{formatCurrency(inv.total, inv.currency)}</TableCell>
            <TableCell className="text-sm text-green-600">{formatCurrency(inv.amount_paid, inv.currency)}</TableCell>
            <TableCell className="text-sm text-slate-500">{inv.currency}</TableCell>
          </TableRow>
        ))}
        {data?.length === 0 && (
          <TableRow>
            <TableCell colSpan={7} className="text-center text-slate-500 py-8">No invoices found</TableCell>
          </TableRow>
        )}
      </TableBody>
    </Table>
  );
}

export default function InvoicesPage() {
  const [activeTab, setActiveTab] = useState('all');

  return (
    <div className="space-y-6">
      <div className="flex justify-end">
        <Link href="/invoices/new">
          <Button>
            <Plus className="h-4 w-4 mr-2" /> New Invoice
          </Button>
        </Link>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Invoices</CardTitle>
        </CardHeader>
        <CardContent>
          <Tabs value={activeTab} onValueChange={setActiveTab}>
            <TabsList className="mb-4">
              {STATUS_TABS.map(s => (
                <TabsTrigger key={s} value={s} className="capitalize">{s}</TabsTrigger>
              ))}
            </TabsList>
            {STATUS_TABS.map(s => (
              <TabsContent key={s} value={s}>
                <InvoiceTable status={s} />
              </TabsContent>
            ))}
          </Tabs>
        </CardContent>
      </Card>
    </div>
  );
}
