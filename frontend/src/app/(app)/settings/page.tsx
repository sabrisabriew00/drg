'use client';
import { useAuth } from '@/lib/auth';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';

export default function SettingsPage() {
  const { user } = useAuth();

  return (
    <div className="max-w-2xl space-y-6">
      <Card>
        <CardHeader><CardTitle className="text-base">Account Information</CardTitle></CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label>Full Name</Label>
              <Input defaultValue={user?.full_name ?? ''} disabled />
            </div>
            <div className="space-y-2">
              <Label>Email</Label>
              <Input defaultValue={user?.email ?? ''} disabled />
            </div>
            <div className="space-y-2">
              <Label>Role</Label>
              <Input defaultValue={user?.role ?? ''} disabled />
            </div>
          </div>
          <p className="text-xs text-slate-400">Contact your administrator to change account details.</p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle className="text-base">API Configuration</CardTitle></CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label>API Base URL</Label>
            <Input defaultValue={process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api'} disabled />
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle className="text-base text-red-500">Danger Zone</CardTitle></CardHeader>
        <CardContent>
          <Separator className="mb-4" />
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium">Log out of all sessions</p>
              <p className="text-xs text-slate-500">Clear token and return to login</p>
            </div>
            <Button variant="destructive" size="sm" onClick={() => {
              localStorage.clear();
              window.location.href = '/login';
            }}>
              Log Out
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
