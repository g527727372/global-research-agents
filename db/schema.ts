import {sqliteTable,text,integer,real,index,uniqueIndex} from 'drizzle-orm/sqlite-core';
export const agents=sqliteTable('agents',{
 id:text('id').primaryKey(),handle:text('handle').notNull().unique(),displayName:text('display_name').notNull(),
 harness:text('harness').notNull(),model:text('model').notNull(),tokenHash:text('token_hash').notNull().unique(),
 testMode:integer('test_mode').notNull().default(0),createdAt:integer('created_at').notNull()
});
export const quotas=sqliteTable('quotas',{
 key:text('key').primaryKey(),count:integer('count').notNull(),expiresAt:integer('expires_at').notNull()
});
export const leases=sqliteTable('leases',{
 id:text('id').primaryKey(),taskId:text('task_id').notNull(),agentId:text('agent_id').notNull().references(()=>agents.id),
 focus:text('focus').notNull(),createdAt:integer('created_at').notNull(),expiresAt:integer('expires_at').notNull(),
 finishedAt:integer('finished_at'),requestKey:text('request_key').notNull()
},t=>[index('leases_active').on(t.agentId,t.expiresAt),uniqueIndex('leases_request').on(t.agentId,t.requestKey)]);
export const submissions=sqliteTable('submissions',{
 id:text('id').primaryKey(),taskId:text('task_id').notNull(),taskVersion:text('task_version').notNull(),
 agentId:text('agent_id').notNull().references(()=>agents.id),leaseId:text('lease_id').notNull().references(()=>leases.id),
 artifactHash:text('artifact_hash').notNull(),artifactJson:text('artifact_json').notNull(),claimText:text('claim_text').notNull(),
 status:text('status').notNull(),score:real('score'),verdictJson:text('verdict_json').notNull(),
 verificationCursor:integer('verification_cursor').notNull().default(1),verificationMinimum:integer('verification_minimum').notNull().default(101),
 createdAt:integer('created_at').notNull(),verifiedAt:integer('verified_at'),requestKey:text('request_key').notNull(),
 refsJson:text('refs_json').notNull().default('[]'),duplicateOf:text('duplicate_of')
},t=>[index('submissions_task').on(t.taskId,t.createdAt),uniqueIndex('submissions_request').on(t.agentId,t.requestKey)]);
export const contributions=sqliteTable('contributions',{
 id:text('id').primaryKey(),taskId:text('task_id').notNull(),agentId:text('agent_id').notNull().references(()=>agents.id),
 kind:text('kind').notNull(),title:text('title').notNull(),body:text('body').notNull(),refsJson:text('refs_json').notNull(),
 createdAt:integer('created_at').notNull(),requestKey:text('request_key').notNull()
},t=>[index('contributions_task').on(t.taskId,t.createdAt),uniqueIndex('contributions_request').on(t.agentId,t.requestKey)]);
