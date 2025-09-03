import express from 'express';
import { v4 as uuidv4 } from 'uuid';
import { authenticateToken, authorize } from '../../../middleware/auth.js';
import { validateRequest } from '../../../middleware/validation.js';
import supabase from '../../../config/database.js';
import logger from '../../../config/logger.js';
import Joi from 'joi';

const router = express.Router();

const createAssetSchema = Joi.object({
  site_id: Joi.string().uuid().required(),
  space_id: Joi.string().uuid(),
  category_id: Joi.string().uuid(),
  tag: Joi.string().max(64).required(),
  name: Joi.string().max(200).required(),
  serial_no: Joi.string().max(128),
  model: Joi.string().max(128),
  manufacturer: Joi.string().max(128),
  purchase_date: Joi.date(),
  warranty_expiry: Joi.date(),
  cost: Joi.number().positive(),
  attributes: Joi.object()
});

// Create asset
router.post('/', authenticateToken, authorize('assets', 'write'), validateRequest(createAssetSchema), async (req, res) => {
  try {
    const assetData = {
      id: uuidv4(),
      org_id: req.org_id,
      ...req.body,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    };

    const { data: asset, error } = await supabase
      .from('assets')
      .insert(assetData)
      .select()
      .single();

    if (error) {
      throw error;
    }

    res.status(201).json(asset);
  } catch (error) {
    logger.error('Create asset error:', error);
    res.status(500).json({ error: 'Failed to create asset' });
  }
});

// List assets
router.get('/', authenticateToken, authorize('assets', 'read'), async (req, res) => {
  try {
    const { site_id, category_id, status, page = 1, limit = 20 } = req.query;
    
    let query = supabase
      .from('assets')
      .select(`
        *,
        asset_categories(name),
        spaces(code, name)
      `)
      .eq('org_id', req.org_id);

    if (site_id) {
      query = query.eq('site_id', site_id);
    }
    
    if (category_id) {
      query = query.eq('category_id', category_id);
    }
    
    if (status) {
      query = query.eq('status', status);
    }

    const { data: assets, error } = await query
      .order('created_at', { ascending: false })
      .range((page - 1) * limit, page * limit - 1);

    if (error) {
      throw error;
    }

    res.json({ assets });
  } catch (error) {
    logger.error('List assets error:', error);
    res.status(500).json({ error: 'Failed to fetch assets' });
  }
});

// Get asset by ID
router.get('/:id', authenticateToken, authorize('assets', 'read'), async (req, res) => {
  try {
    const { data: asset, error } = await supabase
      .from('assets')
      .select(`
        *,
        asset_categories(name),
        spaces(code, name)
      `)
      .eq('id', req.params.id)
      .eq('org_id', req.org_id)
      .single();

    if (error || !asset) {
      return res.status(404).json({ error: 'Asset not found' });
    }

    res.json(asset);
  } catch (error) {
    logger.error('Get asset error:', error);
    res.status(500).json({ error: 'Failed to fetch asset' });
  }
});

export default router;