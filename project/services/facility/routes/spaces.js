import express from 'express';
import { v4 as uuidv4 } from 'uuid';
import { authenticateToken, authorize } from '../../../middleware/auth.js';
import { validateRequest } from '../../../middleware/validation.js';
import supabase from '../../../config/database.js';
import logger from '../../../config/logger.js';
import Joi from 'joi';

const router = express.Router();

const createSpaceSchema = Joi.object({
  site_id: Joi.string().uuid().required(),
  code: Joi.string().max(64).required(),
  name: Joi.string().max(128),
  kind: Joi.string().valid('room', 'apartment', 'shop', 'office', 'warehouse', 'meeting_room', 'hall', 'common_area', 'parking').required(),
  floor: Joi.string().max(32),
  building_block: Joi.string().max(64),
  area_sqft: Joi.number().positive(),
  beds: Joi.number().integer().min(0),
  baths: Joi.number().integer().min(0),
  attributes: Joi.object()
});

// Create space
router.post('/', authenticateToken, authorize('spaces', 'write'), validateRequest(createSpaceSchema), async (req, res) => {
  try {
    const spaceData = {
      id: uuidv4(),
      org_id: req.org_id,
      ...req.body,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    };

    const { data: space, error } = await supabase
      .from('spaces')
      .insert(spaceData)
      .select()
      .single();

    if (error) {
      throw error;
    }

    // Log audit
    await supabase
      .from('audit_logs')
      .insert({
        id: uuidv4(),
        org_id: req.org_id,
        actor_user_id: req.user.id,
        resource: 'space',
        resource_id: space.id,
        action: 'create',
        after: space,
        ts: new Date().toISOString()
      });

    res.status(201).json(space);
  } catch (error) {
    logger.error('Create space error:', error);
    res.status(500).json({ error: 'Failed to create space' });
  }
});

// List spaces
router.get('/', authenticateToken, authorize('spaces', 'read'), async (req, res) => {
  try {
    const { site_id, kind, status, page = 1, limit = 20 } = req.query;
    
    let query = supabase
      .from('spaces')
      .select('*')
      .eq('org_id', req.org_id);

    if (site_id) {
      query = query.eq('site_id', site_id);
    }
    
    if (kind) {
      query = query.eq('kind', kind);
    }
    
    if (status) {
      query = query.eq('status', status);
    }

    const { data: spaces, error, count } = await query
      .order('created_at', { ascending: false })
      .range((page - 1) * limit, page * limit - 1);

    if (error) {
      throw error;
    }

    res.json({
      spaces,
      pagination: {
        page: parseInt(page),
        limit: parseInt(limit),
        total: count
      }
    });
  } catch (error) {
    logger.error('List spaces error:', error);
    res.status(500).json({ error: 'Failed to fetch spaces' });
  }
});

// Get space by ID
router.get('/:id', authenticateToken, authorize('spaces', 'read'), async (req, res) => {
  try {
    const { data: space, error } = await supabase
      .from('spaces')
      .select('*')
      .eq('id', req.params.id)
      .eq('org_id', req.org_id)
      .single();

    if (error || !space) {
      return res.status(404).json({ error: 'Space not found' });
    }

    res.json(space);
  } catch (error) {
    logger.error('Get space error:', error);
    res.status(500).json({ error: 'Failed to fetch space' });
  }
});

// Update space
router.put('/:id', authenticateToken, authorize('spaces', 'write'), async (req, res) => {
  try {
    const { data: oldSpace } = await supabase
      .from('spaces')
      .select('*')
      .eq('id', req.params.id)
      .eq('org_id', req.org_id)
      .single();

    const { data: space, error } = await supabase
      .from('spaces')
      .update({
        ...req.body,
        updated_at: new Date().toISOString()
      })
      .eq('id', req.params.id)
      .eq('org_id', req.org_id)
      .select()
      .single();

    if (error) {
      throw error;
    }

    // Log audit
    await supabase
      .from('audit_logs')
      .insert({
        id: uuidv4(),
        org_id: req.org_id,
        actor_user_id: req.user.id,
        resource: 'space',
        resource_id: space.id,
        action: 'update',
        before: oldSpace,
        after: space,
        ts: new Date().toISOString()
      });

    res.json(space);
  } catch (error) {
    logger.error('Update space error:', error);
    res.status(500).json({ error: 'Failed to update space' });
  }
});

export default router;