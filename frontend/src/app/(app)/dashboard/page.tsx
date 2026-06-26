'use client';
import { useDashboard } from '@/hooks/useDashboard';
import KPICard from '@/components/dashboard/KPICard';
import RevenueChart from '@/components/dashboard/RevenueChart';
import CashFlowChart from '@/components/dashboard/CashFlowChart';
import InsightsPanel from '@/components/dashboard/InsightsPanel';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { TrendingUp, TrendingDown, DollarSign, AlertCircle } from 'lucide-react';
import { formatDate } from '@/lib/utils';

export default function DashboardPage() {
  const { data, isLoading, error } = useDashboard();

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="h-28 rounded-xl bg-slate-200 animate-pulse" />
          ))}
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="flex items-center justify-center h-64">
        <p className="text-red-500">Failed to load dashboard data</p>
      </div>
    );
  }

  const urgentDeadlines = data.tax_deadlines_next_30_days.filter(d => d.days_remaining <= 30);

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <KPICard
          title="Monthly Revenue"
          value={data.current_month.revenue}
          icon={TrendingUp}
          iconColor="text-green-600"
        />
        <KPICard
          title="Monthly Expenses"
          value={data.current_month.expenses}
          icon={TrendingDown}
          iconColor="text-red-500"
        />
        <KPICard
          title="Net Income"
          value={data.current_month.net_income}
          icon={DollarSign}
          iconColor="text-blue-600"
        />
        <KPICard
          title="Overdue Invoices"
          value={data.invoices.overdue_amount}
          icon={AlertCircle}
          iconColor="text-orange-500"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <RevenueChart data={data.monthly_cash_flow} />
        <CashFlowChart data={data.monthly_cash_flow} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <InsightsPanel />
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Upcoming Tax Deadlines</CardTitle>
          </CardHeader>
          <CardContent>
            {urgentDeadlines.length === 0 ? (
              <p className="text-sm text-slate-500">No upcoming deadlines in the next 30 days</p>
            ) : (
              <div className="space-y-3">
                {urgentDeadlines.map(d => (
                  <div key={d.id} className="flex items-center justify-between p-3 rounded-lg bg-slate-50">
                    <div>
                      <p className="text-sm font-medium">{d.name}</p>
                      <p className="text-xs text-slate-500">{d.tax_type} · {formatDate(d.deadline_date)}</p>
                    </div>
                    <span className={`text-xs font-semibold px-2 py-1 rounded-full ${
                      d.days_remaining <= 7 ? 'bg-red-100 text-red-700' :
                      d.days_remaining <= 30 ? 'bg-orange-100 text-orange-700' :
                      'bg-green-100 text-green-700'
                    }`}>
                      {d.days_remaining}d
                    </span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
