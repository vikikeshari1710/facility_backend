import supabase from '../config/database.js';

export const executeWithRLS = async (orgId, callback) => {
  try {
    // Set organization context for RLS
    await supabase.rpc('set_current_org', { org_id: orgId });
    
    const result = await callback();
    return result;
  } catch (error) {
    throw error;
  }
};

export const paginate = (query, page = 1, limit = 20) => {
  const offset = (page - 1) * limit;
  return query.range(offset, offset + limit - 1);
};

export const buildFilters = (query, filters = {}) => {
  Object.entries(filters).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      query = query.eq(key, value);
    }
  });
  return query;
};