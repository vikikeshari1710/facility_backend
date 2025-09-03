import express from 'express';
import { v4 as uuidv4 } from 'uuid';
import { authenticateToken, authorize } from '../../../middleware/auth.js';
import { validateRequest } from '../../../middleware/validation.js';
import supabase from '../../../config/database.js';
import logger from '../../../config/logger.js';
import Joi from 'joi';

const router = express.Router();

const createWorkOrderSchema = Joi.object({
  site_id: Joi.string().uuid().required(),
  asset_id: Joi.string().uuid(),
  space_id: Joi.string().uuid(),
  title: Joi.string().max(200).required(),
  description: Joi.string(),
  priority: Joi.string().valid('low', 'medium', 'high', 'critical').default('medium'),
  type: Joi.string().valid('corrective', 'preventive', 'inspection', 'project').required(),
  due_at: Joi.date(),
  assigned_to: Joi.string().uuid()
});

// Create work order
router.post('/', authenticateToken, authorize('work_orders', 'write'), validateRequest(createWorkOrderSchema), async (req, res) => {
  try {
    const workOrderData = {
      id: uuidv4(),
      org_id: req.org_id,
      ...req.body,
      created_by: req.user.id,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    };

    const { data: workOrder, error } = await supabase
      .from('work_orders')
      .insert(workOrderData)
      .select()
      .single();

    if (error) {
      throw error;
    }

    res.status(201).json(workOrder);
  } catch (error) {
    logger.error('Create work order error:', error);
    res.status(500).json({ error: 'Failed to create work order' });
  }
});

// List work orders
router.get('/', authenticateToken, authorize('work_orders', 'read'), async (req, res) => {
  try {
    const { site_id, status, assigned_to, page = 1, limit = 20 } = req.query;
    
    let query = supabase
      .from('work_orders')
      .select(`
        *,
        assets(tag, name),
        spaces(code, name),
        users!assigned_to(full_name)
      `)
      .eq('org_id', req.org_id);

    if (site_id) {
      query = query.eq('site_id', site_id);
    }
    
    if (status) {
      query = query.eq('status', status);
    }
    
    if (assigned_to) {
      query = query.eq('assigned_to', assigned_to);
    }

    const { data: workOrders, error } = await query
      .order('created_at', { ascending: false })
      .range((page - 1) * limit, page * limit - 1);

    if (error) {
      throw error;
    }

    res.json({ work_orders: workOrders });
  } catch (error) {
    logger.error('List work orders error:', error);
    res.status(500).json({ error: 'Failed to fetch work orders' });
  }
});

// Update work order status
router.patch('/:id/status', authenticateToken, authorize('work_orders', 'write'), async (req, res) => {
  try {
    const { status } = req.body;
    
    const { data: workOrder, error } = await supabase
      .from('work_orders')
      .update({
        status,
        updated_at: new Date().toISOString()
      })
      .eq('id', req.params.id)
      .eq('org_id', req.org_id)
      .select()
      .single();

    if (error) {
      throw error;
    }

    res.json(workOrder);
  } catch (error) {
    logger.error('Update work order status error:', error);
    res.status(500).json({ error: 'Failed to update work order status' });
  }
});

export default router;