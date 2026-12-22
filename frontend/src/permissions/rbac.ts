import { User } from "../types";

export function hasPermission(user: User | null, permission?: string): boolean {
  if (!permission) return true;
  if (!user) return false;
  if (user.is_super_admin) return true;
  return user.permissions?.includes(permission) ?? false;
}

export function hasAnyRole(user: User | null, roleSlugs: string[]): boolean {
  if (!user) return false;
  if (user.is_super_admin) return true;
  return user.roles?.some((r) => roleSlugs.includes(r.slug)) ?? false;
}
