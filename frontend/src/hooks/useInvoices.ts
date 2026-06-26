import { useQuery } from '@tanstack/react-query';
import api from '@/lib/api';
import { Invoice } from '@/lib/types';

export function useInvoices(status?: string) {
  return useQuery<Invoice[]>({
    queryKey: ['invoices', status],
    queryFn: async () => {
      const params = status ? `?status=${status}` : '';
      const res = await api.get(`/invoices${params}`);
      return res.data;
    },
  });
}
