import { LucideIcon } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { formatCurrency } from '@/lib/utils';
import { cn } from '@/lib/utils';

interface KPICardProps {
  title: string;
  value: number;
  currency?: string;
  change?: number;
  icon: LucideIcon;
  iconColor?: string;
}

export default function KPICard({ title, value, currency = 'USD', change, icon: Icon, iconColor = 'text-blue-600' }: KPICardProps) {
  return (
    <Card>
      <CardContent className="p-6">
        <div className="flex items-center justify-between mb-4">
          <p className="text-sm font-medium text-slate-500">{title}</p>
          <div className={cn('p-2 rounded-lg bg-slate-100', iconColor)}>
            <Icon className="h-4 w-4" />
          </div>
        </div>
        <p className="text-2xl font-bold text-slate-800">{formatCurrency(value, currency)}</p>
        {change !== undefined && (
          <p className={cn('text-xs mt-1', change >= 0 ? 'text-green-600' : 'text-red-500')}>
            {change >= 0 ? '+' : ''}{change.toFixed(1)}% from last month
          </p>
        )}
      </CardContent>
    </Card>
  );
}
