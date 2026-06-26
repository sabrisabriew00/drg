'use client';
import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { useForm, useFieldArray } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import api from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Separator } from '@/components/ui/separator';
import { Plus, Trash2 } from 'lucide-react';
import { formatCurrency } from '@/lib/utils';

const lineItemSchema = z.object({
  description: z.string().min(1, 'Required'),
  quantity: z.coerce.number().positive('Must be positive'),
  unit_price: z.coerce.number().nonnegative(),
  tax_rate: z.coerce.number().min(0).max(100),
  discount_rate: z.coerce.number().min(0).max(100),
});

const schema = z.object({
  invoice_number: z.string().min(1, 'Invoice number required'),
  issue_date: z.string().min(1, 'Issue date required'),
  due_date: z.string().min(1, 'Due date required'),
  currency: z.string().min(3).max(3),
  notes: z.string().optional(),
  line_items: z.array(lineItemSchema).min(1, 'At least one line item required'),
});

type FormData = z.infer<typeof schema>;

export default function NewInvoicePage() {
  const router = useRouter();
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const { register, control, handleSubmit, watch, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      currency: 'USD',
      line_items: [{ description: '', quantity: 1, unit_price: 0, tax_rate: 0, discount_rate: 0 }],
    },
  });

  const { fields, append, remove } = useFieldArray({ control, name: 'line_items' });
  const lineItems = watch('line_items');

  const calcSubtotal = () =>
    lineItems.reduce((acc, item) => {
      const disc = item.unit_price * item.quantity * (item.discount_rate / 100);
      return acc + item.unit_price * item.quantity - disc;
    }, 0);

  const calcTax = () =>
    lineItems.reduce((acc, item) => {
      const base = item.unit_price * item.quantity * (1 - item.discount_rate / 100);
      return acc + base * (item.tax_rate / 100);
    }, 0);

  const subtotal = calcSubtotal();
  const taxAmount = calcTax();
  const total = subtotal + taxAmount;

  const onSubmit = async (data: FormData) => {
    setLoading(true);
    setError('');
    try {
      await api.post('/invoices', data);
      router.push('/invoices');
    } catch (e: unknown) {
      const err = e as { response?: { data?: { detail?: string } } };
      setError(err?.response?.data?.detail || 'Failed to create invoice');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        {error && (
          <div className="p-3 text-sm text-red-600 bg-red-50 rounded-lg border border-red-200">{error}</div>
        )}

        <Card>
          <CardHeader><CardTitle className="text-base">Invoice Details</CardTitle></CardHeader>
          <CardContent className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label>Invoice Number</Label>
              <Input placeholder="INV-001" {...register('invoice_number')} />
              {errors.invoice_number && <p className="text-xs text-red-500">{errors.invoice_number.message}</p>}
            </div>
            <div className="space-y-2">
              <Label>Currency</Label>
              <Input placeholder="USD" maxLength={3} {...register('currency')} />
            </div>
            <div className="space-y-2">
              <Label>Issue Date</Label>
              <Input type="date" {...register('issue_date')} />
              {errors.issue_date && <p className="text-xs text-red-500">{errors.issue_date.message}</p>}
            </div>
            <div className="space-y-2">
              <Label>Due Date</Label>
              <Input type="date" {...register('due_date')} />
              {errors.due_date && <p className="text-xs text-red-500">{errors.due_date.message}</p>}
            </div>
            <div className="space-y-2 col-span-2">
              <Label>Notes (optional)</Label>
              <Input placeholder="Payment terms, notes..." {...register('notes')} />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="text-base">Line Items</CardTitle>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => append({ description: '', quantity: 1, unit_price: 0, tax_rate: 0, discount_rate: 0 })}
              >
                <Plus className="h-4 w-4 mr-1" /> Add Item
              </Button>
            </div>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="grid grid-cols-12 gap-2 text-xs font-medium text-slate-500 pb-1">
              <div className="col-span-4">Description</div>
              <div className="col-span-2">Qty</div>
              <div className="col-span-2">Unit Price</div>
              <div className="col-span-1">Tax %</div>
              <div className="col-span-1">Disc %</div>
              <div className="col-span-1">Total</div>
              <div className="col-span-1"></div>
            </div>
            {fields.map((field, index) => {
              const item = lineItems[index] ?? { quantity: 0, unit_price: 0, discount_rate: 0, tax_rate: 0 };
              const lineTotal = item.unit_price * item.quantity * (1 - (item.discount_rate ?? 0) / 100) * (1 + (item.tax_rate ?? 0) / 100);
              return (
                <div key={field.id} className="grid grid-cols-12 gap-2 items-start">
                  <div className="col-span-4">
                    <Input placeholder="Description" {...register(`line_items.${index}.description`)} />
                    {errors.line_items?.[index]?.description && (
                      <p className="text-xs text-red-500 mt-1">{errors.line_items[index]?.description?.message}</p>
                    )}
                  </div>
                  <div className="col-span-2">
                    <Input type="number" min="0.01" step="0.01" {...register(`line_items.${index}.quantity`)} />
                  </div>
                  <div className="col-span-2">
                    <Input type="number" min="0" step="0.01" {...register(`line_items.${index}.unit_price`)} />
                  </div>
                  <div className="col-span-1">
                    <Input type="number" min="0" max="100" step="0.1" {...register(`line_items.${index}.tax_rate`)} />
                  </div>
                  <div className="col-span-1">
                    <Input type="number" min="0" max="100" step="0.1" {...register(`line_items.${index}.discount_rate`)} />
                  </div>
                  <div className="col-span-1 flex items-center pt-2">
                    <span className="text-sm font-medium">{formatCurrency(lineTotal)}</span>
                  </div>
                  <div className="col-span-1 flex items-center pt-1">
                    {fields.length > 1 && (
                      <button type="button" onClick={() => remove(index)} className="text-red-400 hover:text-red-600">
                        <Trash2 className="h-4 w-4" />
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
            <Separator className="my-3" />
            <div className="flex justify-end">
              <div className="space-y-1 text-sm min-w-48">
                <div className="flex justify-between">
                  <span className="text-slate-500">Subtotal</span>
                  <span className="font-medium">{formatCurrency(subtotal)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Tax</span>
                  <span className="font-medium">{formatCurrency(taxAmount)}</span>
                </div>
                <Separator />
                <div className="flex justify-between font-semibold text-base">
                  <span>Total</span>
                  <span>{formatCurrency(total)}</span>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <div className="flex justify-end gap-3">
          <Button type="button" variant="outline" onClick={() => router.push('/invoices')}>Cancel</Button>
          <Button type="submit" disabled={loading}>{loading ? 'Creating...' : 'Create Invoice'}</Button>
        </div>
      </form>
    </div>
  );
}
