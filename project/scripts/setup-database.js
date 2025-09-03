import supabase from '../config/database.js';
import logger from '../config/logger.js';

const createRLSFunction = async () => {
  const { error } = await supabase.rpc('exec_sql', {
    sql: `
      CREATE OR REPLACE FUNCTION set_current_org(org_id uuid)
      RETURNS void
      LANGUAGE plpgsql
      AS $$
      BEGIN
        PERFORM set_config('app.org_id', org_id::text, false);
      END;
      $$;
    `
  });

  if (error) {
    logger.error('Failed to create RLS function:', error);
  } else {
    logger.info('RLS function created successfully');
  }
};

const setupDatabase = async () => {
  try {
    logger.info('Setting up database...');
    
    // Create RLS helper function
    await createRLSFunction();
    
    logger.info('Database setup completed');
  } catch (error) {
    logger.error('Database setup failed:', error);
  }
};

// Run setup if called directly
if (process.argv[1] === new URL(import.meta.url).pathname) {
  setupDatabase();
}

export default setupDatabase;