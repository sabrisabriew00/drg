export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  org_id: string;
}

export interface Organization {
  id: string;
  name: string;
  country: string;
  currency: string;
}

export interface AuthState {
  user: User | null;
  token: string | null;
}

export interface Transaction {
  id: string;
  amount: number;
  transaction_type: 'income' | 'expense' | 'transfer' | 'refund';
  status: string;
  date: string;
  description: string | null;
  is_duplicate: boolean;
  is_suspicious: boolean;
  is_tax_deductible: boolean;
  category_id: string | null;
  ai_category_suggestion: string | null;
}

export interface Contact {
  id: string;
  name: string;
  email: string | null;
  phone: string | null;
  contact_type: 'customer' | 'vendor' | 'both';
  address: string | null;
}

export interface InvoiceLineItem {
  description: string;
  quantity: number;
  unit_price: number;
  tax_rate: number;
  discount_rate: number;
}

export interface Invoice {
  id: string;
  invoice_number: string;
  status: string;
  issue_date: string;
  due_date: string;
  subtotal: number;
  tax_amount: number;
  total: number;
  amount_paid: number;
  currency: string;
  contact_id: string | null;
  line_items: InvoiceLineItem[];
  notes: string | null;
}

export interface PLReport {
  report_type: string;
  period: { start: string; end: string };
  revenue: { total: number; breakdown: { category: string; amount: number }[] };
  expenses: { total: number; breakdown: { category: string; amount: number }[] };
  net_income: number;
  profit_margin: number;
}

export interface BalanceSheetReport {
  report_type: string;
  as_of: string;
  assets: { total: number; breakdown: { category: string; amount: number }[] };
  liabilities: { total: number; breakdown: { category: string; amount: number }[] };
  equity: { total: number; breakdown: { category: string; amount: number }[] };
}

export interface CashFlowReport {
  report_type: string;
  period: { start: string; end: string };
  monthly_breakdown: MonthlyCashFlow[];
  total_inflow: number;
  total_outflow: number;
  net_cash_flow: number;
}

export interface MonthlyCashFlow {
  month: string;
  income: number;
  expense: number;
  net: number;
}

export interface TaxDeadline {
  id: string;
  name: string;
  deadline_date: string;
  tax_type: string;
  days_remaining: number;
  description: string | null;
}

export interface TaxSummary {
  year: number;
  gross_income: number;
  total_deductions: number;
  net_taxable_income: number;
  estimated_tax: number;
  quarterly_estimate: number;
  deductions_breakdown: { category: string; amount: number }[];
}

export interface DashboardSummary {
  current_month: {
    revenue: number;
    expenses: number;
    net_income: number;
    profit_margin: number;
  };
  year_to_date: {
    revenue: number;
    expenses: number;
    net_income: number;
  };
  invoices: {
    overdue_count: number;
    overdue_amount: number;
  };
  tax_deadlines_next_30_days: TaxDeadline[];
  monthly_cash_flow: MonthlyCashFlow[];
}

export interface AIInsight {
  title: string;
  description: string;
  severity: 'info' | 'warning' | 'critical';
  action: string | null;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface AIResponse {
  response: string;
  tool_calls_used: string[];
  conversation_history: ChatMessage[];
}
