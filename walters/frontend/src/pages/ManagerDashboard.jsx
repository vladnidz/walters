import React, { useEffect, useState, useCallback } from 'react';
import { getMenu, createMenuItem, updateMenuItem, deleteMenuItem } from '../api/menu';
import { getAnalytics, createStaff, getPricingRules, createPricingRule, deletePricingRule } from '../api/manager';
import { RevenueChart, TopDishesChart, PeakHoursChart } from '../components/AnalyticsChart';

const TABS = ['Menu', 'Staff', 'Pricing', 'Analytics'];

const styles = {
  page: { minHeight: '100vh', background: '#f5f5f5' },
  header: {
    background: '#fff', padding: '14px 24px',
    boxShadow: '0 1px 4px rgba(0,0,0,0.08)',
    display: 'flex', alignItems: 'center', justifyContent: 'space-between',
  },
  title: { fontWeight: 800, fontSize: 18, letterSpacing: 1 },
  tabs: { display: 'flex', background: '#fff', borderBottom: '2px solid #f0f0f0', paddingLeft: 24 },
  tab: (active) => ({
    padding: '12px 20px', border: 'none', background: 'none',
    fontWeight: active ? 700 : 500, fontSize: 14,
    color: active ? '#222' : '#888', cursor: 'pointer',
    borderBottom: active ? '2px solid #222' : '2px solid transparent',
    marginBottom: -2,
  }),
  content: { padding: 24, maxWidth: 900, margin: '0 auto' },
  card: { background: '#fff', borderRadius: 12, padding: 20, marginBottom: 20, boxShadow: '0 1px 4px rgba(0,0,0,0.06)' },
  sectionTitle: { fontWeight: 700, fontSize: 14, marginBottom: 14, color: '#333' },
  table: { width: '100%', borderCollapse: 'collapse' },
  th: { textAlign: 'left', fontSize: 12, fontWeight: 600, color: '#888', padding: '6px 8px', borderBottom: '1px solid #f0f0f0' },
  td: { padding: '10px 8px', fontSize: 13, borderBottom: '1px solid #f8f8f8' },
  input: {
    padding: '8px 12px', borderRadius: 8, border: '1.5px solid #e0e0e0',
    fontSize: 13, outline: 'none', width: '100%', boxSizing: 'border-box', marginBottom: 8,
  },
  row: { display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 8 },
  btn: (color = '#222', disabled = false) => ({
    padding: '8px 18px', borderRadius: 8, border: 'none',
    background: disabled ? '#ccc' : color, color: '#fff',
    fontWeight: 600, fontSize: 13, cursor: disabled ? 'not-allowed' : 'pointer',
  }),
  deleteBtn: {
    padding: '4px 10px', borderRadius: 6, border: '1px solid #e74c3c',
    background: '#fff', color: '#e74c3c', fontSize: 12, cursor: 'pointer', marginLeft: 6,
  },
  editBtn: {
    padding: '4px 10px', borderRadius: 6, border: '1px solid #4f46e5',
    background: '#fff', color: '#4f46e5', fontSize: 12, cursor: 'pointer',
  },
  error: { background: '#fde8e8', color: '#e74c3c', borderRadius: 8, padding: '8px 12px', fontSize: 13, marginBottom: 12 },
  success: { background: '#d4edda', color: '#155724', borderRadius: 8, padding: '8px 12px', fontSize: 13, marginBottom: 12 },
  periodRow: { display: 'flex', gap: 8, marginBottom: 20 },
  periodBtn: (active) => ({
    padding: '6px 16px', borderRadius: 20, border: '1.5px solid',
    borderColor: active ? '#222' : '#ddd', background: active ? '#222' : '#fff',
    color: active ? '#fff' : '#555', fontWeight: 600, fontSize: 12, cursor: 'pointer',
  }),
};

function MenuTab() {
  const [items, setItems] = useState([]);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({ name: '', description: '', price: '', category: '', image_url: '', available: true });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const fetchItems = useCallback(() => {
    getMenu().then((r) => setItems(r.data)).catch(() => {});
  }, []);

  useEffect(() => { fetchItems(); }, [fetchItems]);

  const set = (f) => (e) => setForm((p) => ({ ...p, [f]: e.target.type === 'checkbox' ? e.target.checked : e.target.value }));

  const handleSave = async () => {
    setError(''); setSuccess('');
    if (!form.name || !form.price || !form.category) {
      setError('Name, price and category are required');
      return;
    }
    setLoading(true);
    try {
      if (editing) {
        await updateMenuItem(editing.id, form);
        setSuccess('Item updated');
      } else {
        await createMenuItem(form);
        setSuccess('Item created');
      }
      setEditing(null);
      setForm({ name: '', description: '', price: '', category: '', image_url: '', available: true });
      fetchItems();
    } catch (err) {
      setError(err.response?.data?.detail || 'Save failed');
    } finally {
      setLoading(false);
    }
  };

  const handleEdit = (item) => {
    setEditing(item);
    setForm({ name: item.name, description: item.description || '', price: item.price, category: item.category, image_url: item.image_url || '', available: item.available });
    setError(''); setSuccess('');
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this item?')) return;
    try {
      await deleteMenuItem(id);
      fetchItems();
    } catch (_) {}
  };

  return (
    <div>
      <div style={styles.card}>
        <div style={styles.sectionTitle}>{editing ? 'Edit Item' : 'Add Item'}</div>
        {error && <div style={styles.error}>{error}</div>}
        {success && <div style={styles.success}>{success}</div>}
        <div style={styles.row}>
          <div style={{ flex: 2, minWidth: 150 }}>
            <input style={styles.input} placeholder="Name *" value={form.name} onChange={set('name')} disabled={loading} />
          </div>
          <div style={{ flex: 1, minWidth: 80 }}>
            <input style={styles.input} placeholder="Price *" type="number" step="0.01" value={form.price} onChange={set('price')} disabled={loading} />
          </div>
          <div style={{ flex: 1, minWidth: 100 }}>
            <input style={styles.input} placeholder="Category *" value={form.category} onChange={set('category')} disabled={loading} />
          </div>
        </div>
        <input style={styles.input} placeholder="Description" value={form.description} onChange={set('description')} disabled={loading} />
        <input style={styles.input} placeholder="Image URL" value={form.image_url} onChange={set('image_url')} disabled={loading} />
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 10 }}>
          <input type="checkbox" checked={form.available} onChange={set('available')} id="avail" />
          <label htmlFor="avail" style={{ fontSize: 13 }}>Available</label>
        </div>
        <div style={styles.row}>
          <button style={styles.btn('#4f46e5', loading)} onClick={handleSave} disabled={loading}>
            {loading ? 'Saving...' : editing ? 'UPDATE' : 'ADD ITEM'}
          </button>
          {editing && (
            <button style={styles.btn('#888')} onClick={() => { setEditing(null); setForm({ name: '', description: '', price: '', category: '', image_url: '', available: true }); }}>
              CANCEL
            </button>
          )}
        </div>
      </div>

      <div style={styles.card}>
        <div style={styles.sectionTitle}>Menu Items ({items.length})</div>
        <table style={styles.table}>
          <thead>
            <tr>
              <th style={styles.th}>Name</th>
              <th style={styles.th}>Category</th>
              <th style={styles.th}>Price</th>
              <th style={styles.th}>Status</th>
              <th style={styles.th}>Actions</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id}>
                <td style={styles.td}>{item.name}</td>
                <td style={styles.td}>{item.category}</td>
                <td style={styles.td}>${Number(item.price).toFixed(2)}</td>
                <td style={styles.td}>
                  <span style={{ color: item.available ? '#27ae60' : '#e74c3c', fontWeight: 600, fontSize: 12 }}>
                    {item.available ? 'Available' : 'Unavailable'}
                  </span>
                </td>
                <td style={styles.td}>
                  <button style={styles.editBtn} onClick={() => handleEdit(item)}>Edit</button>
                  <button style={styles.deleteBtn} onClick={() => handleDelete(item.id)}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function StaffTab() {
  const [form, setForm] = useState({ username: '', email: '', password: '', role: 'waiter' });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const set = (f) => (e) => setForm((p) => ({ ...p, [f]: e.target.value }));

  const handleCreate = async () => {
    setError(''); setSuccess('');
    if (!form.username || !form.email || !form.password) {
      setError('All fields required');
      return;
    }
    setLoading(true);
    try {
      await createStaff(form);
      setSuccess(`Staff member "${form.username}" created successfully`);
      setForm({ username: '', email: '', password: '', role: 'waiter' });
    } catch (err) {
      setError(err.response?.data?.detail || JSON.stringify(err.response?.data) || 'Failed to create staff');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={styles.card}>
      <div style={styles.sectionTitle}>Create Staff Account</div>
      {error && <div style={styles.error}>{error}</div>}
      {success && <div style={styles.success}>{success}</div>}
      <input style={styles.input} placeholder="Username" value={form.username} onChange={set('username')} disabled={loading} />
      <input style={styles.input} placeholder="Email" type="email" value={form.email} onChange={set('email')} disabled={loading} />
      <input style={styles.input} placeholder="Password" type="password" value={form.password} onChange={set('password')} disabled={loading} />
      <div style={{ marginBottom: 12 }}>
        <select
          style={{ ...styles.input, marginBottom: 0 }}
          value={form.role}
          onChange={set('role')}
          disabled={loading}
        >
          <option value="waiter">Waiter</option>
          <option value="kitchen_staff">Kitchen Staff</option>
          <option value="manager">Manager</option>
        </select>
      </div>
      <button style={styles.btn('#4f46e5', loading)} onClick={handleCreate} disabled={loading}>
        {loading ? 'Creating...' : 'CREATE STAFF'}
      </button>
    </div>
  );
}

function PricingTab() {
  const [rules, setRules] = useState([]);
  const [form, setForm] = useState({ demand_threshold: '', multiplier: '', time_start: '', time_end: '' });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const fetchRules = useCallback(() => {
    getPricingRules().then((r) => setRules(r.data)).catch(() => setRules([]));
  }, []);

  useEffect(() => { fetchRules(); }, [fetchRules]);

  const set = (f) => (e) => setForm((p) => ({ ...p, [f]: e.target.value }));

  const handleCreate = async () => {
    setError(''); setSuccess('');
    if (!form.demand_threshold || !form.multiplier) {
      setError('Demand threshold and multiplier are required');
      return;
    }
    setLoading(true);
    try {
      await createPricingRule(form);
      setSuccess('Pricing rule created');
      setForm({ demand_threshold: '', multiplier: '', time_start: '', time_end: '' });
      fetchRules();
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create rule');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await deletePricingRule(id);
      fetchRules();
    } catch (_) {}
  };

  return (
    <div>
      <div style={styles.card}>
        <div style={styles.sectionTitle}>Add Pricing Rule</div>
        {error && <div style={styles.error}>{error}</div>}
        {success && <div style={styles.success}>{success}</div>}
        <div style={styles.row}>
          <div style={{ flex: 1 }}>
            <input style={styles.input} placeholder="Demand threshold (orders/hr)" type="number" value={form.demand_threshold} onChange={set('demand_threshold')} />
          </div>
          <div style={{ flex: 1 }}>
            <input style={styles.input} placeholder="Multiplier (e.g. 1.2)" type="number" step="0.01" value={form.multiplier} onChange={set('multiplier')} />
          </div>
        </div>
        <div style={styles.row}>
          <div style={{ flex: 1 }}>
            <input style={styles.input} placeholder="Time start (HH:MM)" value={form.time_start} onChange={set('time_start')} />
          </div>
          <div style={{ flex: 1 }}>
            <input style={styles.input} placeholder="Time end (HH:MM)" value={form.time_end} onChange={set('time_end')} />
          </div>
        </div>
        <button style={styles.btn('#4f46e5', loading)} onClick={handleCreate} disabled={loading}>
          {loading ? 'Saving...' : 'ADD RULE'}
        </button>
      </div>

      <div style={styles.card}>
        <div style={styles.sectionTitle}>Active Rules</div>
        {rules.length === 0 ? (
          <div style={{ color: '#aaa', fontSize: 13 }}>No pricing rules configured</div>
        ) : (
          <table style={styles.table}>
            <thead>
              <tr>
                <th style={styles.th}>Demand Threshold</th>
                <th style={styles.th}>Multiplier</th>
                <th style={styles.th}>Time Window</th>
                <th style={styles.th}>Action</th>
              </tr>
            </thead>
            <tbody>
              {rules.map((rule) => (
                <tr key={rule.id}>
                  <td style={styles.td}>{rule.demand_threshold} orders/hr</td>
                  <td style={styles.td}>x{rule.multiplier}</td>
                  <td style={styles.td}>{rule.time_start && rule.time_end ? `${rule.time_start} – ${rule.time_end}` : 'All day'}</td>
                  <td style={styles.td}>
                    <button style={styles.deleteBtn} onClick={() => handleDelete(rule.id)}>Delete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

function AnalyticsTab() {
  const [period, setPeriod] = useState('day');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchAnalytics = useCallback((p) => {
    setLoading(true);
    getAnalytics(p)
      .then((r) => setData(r.data))
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => { fetchAnalytics(period); }, [period, fetchAnalytics]);

  return (
    <div>
      <div style={styles.periodRow}>
        {['day', 'week', 'month'].map((p) => (
          <button key={p} style={styles.periodBtn(period === p)} onClick={() => setPeriod(p)}>
            {p.charAt(0).toUpperCase() + p.slice(1)}
          </button>
        ))}
      </div>

      {loading ? (
        <div style={{ padding: 40, textAlign: 'center', color: '#888' }}>Loading analytics...</div>
      ) : !data ? (
        <div style={{ padding: 40, textAlign: 'center', color: '#aaa' }}>No analytics data available</div>
      ) : (
        <div style={styles.card}>
          {data.revenue && (
            <div style={{ marginBottom: 12 }}>
              <div style={{ fontWeight: 700, fontSize: 22 }}>${Number(data.revenue.total || 0).toFixed(2)}</div>
              <div style={{ fontSize: 12, color: '#888' }}>Total Revenue ({period})</div>
            </div>
          )}
          {data.revenue?.by_day && <RevenueChart data={data.revenue.by_day} />}
          {data.top_dishes && <TopDishesChart data={data.top_dishes} />}
          {data.peak_hours && <PeakHoursChart data={data.peak_hours} />}
          {data.table_turnover && (
            <div style={{ fontSize: 13, color: '#555' }}>
              Avg table turnover: <strong>{Math.round(data.table_turnover.avg_minutes_per_table)} min</strong>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function ManagerDashboard() {
  const [activeTab, setActiveTab] = useState('Menu');

  const renderTab = () => {
    switch (activeTab) {
      case 'Menu': return <MenuTab />;
      case 'Staff': return <StaffTab />;
      case 'Pricing': return <PricingTab />;
      case 'Analytics': return <AnalyticsTab />;
      default: return null;
    }
  };

  return (
    <div style={styles.page}>
      <div style={styles.header}>
        <div style={styles.title}>MANAGER DASHBOARD</div>
      </div>
      <div style={styles.tabs}>
        {TABS.map((tab) => (
          <button key={tab} style={styles.tab(activeTab === tab)} onClick={() => setActiveTab(tab)}>
            {tab}
          </button>
        ))}
      </div>
      <div style={styles.content}>
        {renderTab()}
      </div>
    </div>
  );
}
