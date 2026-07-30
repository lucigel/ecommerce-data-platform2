// TypeScript types mirroring the backend Pydantic schemas.

export interface Category {
  id: string;
  name: string;
  slug: string;
  parent_id: string | null;
}

export interface Product {
  id: string;
  name: string;
  description: string | null;
  price: string; // Decimal serialized as string
  category_id: string | null;
  stock: number;
  image_url: string | null;
  is_active: boolean;
  created_at: string;
  category: Category | null;
  avg_rating: number | null;
}

export interface Paginated<T> {
  data: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface User {
  id: string;
  email: string;
  name: string;
  phone: string | null;
  address: Address | null;
  is_active: boolean;
  created_at: string;
}

export interface Address {
  street: string;
  city: string;
  state: string;
  zip: string;
  country: string;
}

export interface CartItem {
  product_id: string;
  product_name: string;
  unit_price: string;
  quantity: number;
  subtotal: string;
}

export interface Cart {
  items: CartItem[];
  total: string;
  item_count: number;
}

export interface OrderItem {
  id: string;
  product_id: string;
  product_name: string | null;
  quantity: number;
  unit_price: string;
}

export interface Payment {
  id: string;
  amount: string;
  method: string;
  status: string;
  provider_ref: string | null;
  created_at: string;
}

export interface Order {
  id: string;
  user_id: string;
  status: string;
  total_amount: string;
  shipping_address: Address;
  payment_method: string | null;
  fraud_score: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
  items: OrderItem[];
  payments: Payment[];
}

export interface Review {
  id: string;
  user_id: string;
  product_id: string;
  rating: number;
  comment: string | null;
  sentiment_score: string | null;
  created_at: string;
  user_name: string | null;
}

export interface Recommendation {
  recommendation_id: string | null;
  products: Product[];
  reasoning: string;
  model_version: string;
  source: "claude" | "heuristic" | "none";
}

export type PaymentMethod = "credit_card" | "bank_transfer" | "cod";

export const ORDER_STATUS_FLOW = [
  "pending",
  "confirmed",
  "processing",
  "shipped",
  "delivered",
] as const;
