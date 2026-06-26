import { useQuery } from '@tanstack/react-query';
import api from '@/lib/api';
import { Transaction } from '@/lib/types';

interface TransactionFilters {
  start_date?: string;
  end_date?: string;
  transaction_type?: string;
  page?: number;
  page_size?: number;
}

export function useTransactions(filters: TransactionFilters = {}) {
  return useQuery<{ transactions: Transaction[]; total: number; page: number; page_size: number }>({
    queryKey: ['transactions', filters],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (filters.start_date) params.set('start_date', filters.start_date);
      if (filters.end_date) params.set('end_date', filters.end_date);
      if (filters.transaction_type) params.set('transaction_type', filters.transaction_type);
      if (filters.page) params.set('page', String(filters.page));
      if (filters.page_size) params.set('page_size', String(filters.page_size));
      const res = await api.get(`/bookkeeping/transactions?${params}`);
      return res.data;
    },
  });
}
