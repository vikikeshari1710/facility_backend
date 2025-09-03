import jwt from 'jsonwebtoken';
import supabase from '../config/database.js';
import logger from '../config/logger.js';

export const authenticateToken = async (req, res, next) => {
  const authHeader = req.headers.authorization;
  const token = authHeader && authHeader.split(' ')[1];

  if (!token) {
    return res.status(401).json({ error: 'Access token required' });
  }

  try {
    const decoded = jwt.verify(token, process.env.JWT_SECRET);
    
    // Get user details from database
    const { data: user, error } = await supabase
      .from('users')
      .select('*, user_roles(role_id, roles(name, role_policies(*)))')
      .eq('id', decoded.user_id)
      .eq('status', 'active')
      .single();

    if (error || !user) {
      return res.status(401).json({ error: 'Invalid token' });
    }

    // Set organization context for RLS
    await supabase.rpc('set_current_org', { org_id: user.org_id });

    req.user = user;
    req.org_id = user.org_id;
    
    next();
  } catch (error) {
    logger.error('Authentication error:', error);
    return res.status(403).json({ error: 'Invalid or expired token' });
  }
};

export const authorize = (resource, action) => {
  return async (req, res, next) => {
    try {
      // Check RBAC permissions
      const userRoles = req.user.user_roles || [];
      let hasPermission = false;

      for (const userRole of userRoles) {
        const policies = userRole.roles?.role_policies || [];
        
        for (const policy of policies) {
          if (policy.resource === resource && policy.action === action) {
            // Simple condition check - could be more sophisticated
            hasPermission = true;
            break;
          }
        }
        
        if (hasPermission) break;
      }

      if (!hasPermission) {
        return res.status(403).json({ error: 'Insufficient permissions' });
      }

      next();
    } catch (error) {
      logger.error('Authorization error:', error);
      return res.status(500).json({ error: 'Authorization check failed' });
    }
  };
};