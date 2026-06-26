'use client';
import { usePathname } from 'next/navigation';
import { useAuth } from '@/lib/auth';
import { Avatar, AvatarFallback } from '@/components/ui/avatar';

const pageTitles: Record<string, string> = {
  '/dashboard': 'Dashboard',
  '/bookkeeping': 'Bookkeeping',
  '/invoices': 'Invoices',
  '/invoices/new': 'New Invoice',
  '/reports': 'Reports',
  '/tax': 'Tax',
  '/ai-chat': 'AI Chat',
  '/contacts': 'Contacts',
  '/settings': 'Settings',
};

export default function Header() {
  const pathname = usePathname();
  const { user } = useAuth();
  const title = pageTitles[pathname] ?? 'AI Accountant';

  return (
    <header className="h-14 border-b bg-white flex items-center justify-between px-6">
      <h1 className="text-lg font-semibold text-slate-800">{title}</h1>
      <div className="flex items-center gap-3">
        <span className="text-sm text-slate-500">{user?.full_name}</span>
        <Avatar className="h-8 w-8">
          <AvatarFallback className="bg-blue-600 text-white text-sm">
            {user?.full_name?.[0]?.toUpperCase() ?? 'U'}
          </AvatarFallback>
        </Avatar>
      </div>
    </header>
  );
}
