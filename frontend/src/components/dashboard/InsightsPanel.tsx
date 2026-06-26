'use client';
import { useQuery } from '@tanstack/react-query';
import api from '@/lib/api';
import { AIInsight } from '@/lib/types';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { AlertCircle, Info, AlertTriangle } from 'lucide-react';

export default function InsightsPanel() {
  const { data, isLoading, error } = useQuery<AIInsight[]>({
    queryKey: ['ai-insights'],
    queryFn: async () => {
      const res = await api.get('/ai/insights');
      return res.data;
    },
    staleTime: 5 * 60 * 1000,
  });

  const severityIcon = (s: string) => {
    if (s === 'critical') return <AlertCircle className="h-4 w-4 text-red-500" />;
    if (s === 'warning') return <AlertTriangle className="h-4 w-4 text-yellow-500" />;
    return <Info className="h-4 w-4 text-blue-500" />;
  };

  const severityVariant = (s: string): 'destructive' | 'warning' | 'secondary' => {
    if (s === 'critical') return 'destructive';
    if (s === 'warning') return 'warning';
    return 'secondary';
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">AI Insights</CardTitle>
      </CardHeader>
      <CardContent>
        {isLoading && <p className="text-sm text-slate-500">Loading insights...</p>}
        {error && <p className="text-sm text-red-500">Failed to load insights</p>}
        {data && data.length === 0 && <p className="text-sm text-slate-500">No insights available</p>}
        <div className="space-y-3">
          {data?.map((insight, i) => (
            <div key={i} className="flex gap-3 p-3 rounded-lg bg-slate-50">
              {severityIcon(insight.severity)}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <p className="text-sm font-medium">{insight.title}</p>
                  <Badge variant={severityVariant(insight.severity)} className="text-xs">
                    {insight.severity}
                  </Badge>
                </div>
                <p className="text-xs text-slate-600">{insight.description}</p>
                {insight.action && (
                  <p className="text-xs text-blue-600 mt-1 font-medium">{insight.action}</p>
                )}
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
