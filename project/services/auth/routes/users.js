import express from 'express';
import { authenticateToken, authorize } from '../../../middleware/auth.js';
import supabase from '../../../config/database.js';
import logger from '../../../config/logger.js';

const router = express.Router();

// Get current user profile
router.get('/me', authenticateToken, async (req, res) => {
  try {
    const { data: user, error } = await supabase
      .from('users')
      .select(`
        *,
        user_roles(
          roles(id, name, description)
        )
      `)
      .eq('id', req.user.id)
      .single();

    if (error) {
      throw error;
    }

    res.json(user);
  } catch (error) {
    logger.error('Get user profile error:', error);
    res.status(500).json({ error: 'Failed to fetch user profile' });
  }
});

// Update user profile
router.put('/me', authenticateToken, async (req, res) => {
  try {
    const { full_name, email } = req.body;

    const { data: user, error } = await supabase
      .from('users')
      .update({
        full_name,
        email,
        updated_at: new Date().toISOString()
      })
      .eq('id', req.user.id)
      .select()
      .single();

    if (error) {
      throw error;
    }

    res.json(user);
  } catch (error) {
    logger.error('Update user profile error:', error);
    res.status(500).json({ error: 'Failed to update user profile' });
  }
});

// List users (admin only)
router.get('/', authenticateToken, authorize('users', 'read'), async (req, res) => {
  try {
    const { data: users, error } = await supabase
      .from('users')
      .select(`
        *,
        user_roles(
          roles(id, name)
        )
      `)
      .eq('org_id', req.org_id)
      .order('created_at', { ascending: false });

    if (error) {
      throw error;
    }

    res.json({ users });
  } catch (error) {
    logger.error('List users error:', error);
    res.status(500).json({ error: 'Failed to fetch users' });
  }
});

export default router;