import type { ReactNode } from 'react';
import PanelShell from '../../components/PanelShell';
import { clientGet, csrfValue } from '../../lib/session';

export default async function PanelLayout({ children }: { children: ReactNode }) {
  const notifications = await clientGet('/api/notifications');
  const unreadCount = (notifications.items || []).filter((item: {is_read?: boolean}) => !item.is_read).length;
  return <PanelShell csrf={csrfValue()} unreadCount={unreadCount}>{children}</PanelShell>;
}
