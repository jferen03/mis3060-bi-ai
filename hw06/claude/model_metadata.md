# Model metadata — `hw06.pbix`

Exported from **DAX query view** in Power BI Desktop. Run each query, then **Copy** the result grid and paste it under its heading as a table.
*(Use the three queries in `powerbi_dax_guide.md` §2 if they differ from these.)*

## 1. Tables
```DAX
EVALUATE INFO.VIEW.TABLES ()
```
[ID]	[Name]	[Model]	[DataCategory]	[Description]	[IsHidden]	[StorageMode]	[TableStorage]	[Expression]	[ShowAsVariationOnly]	[IsPrivate]	[CalculationGroupPrecedence]	[LineageTag]
12	fact_transactions	cd10675a-62a2-4e0d-b212-7cbe34af9d37	Regular		false	Import	fact transactions (12)		false	false		a4ac2403-156b-4240-91cf-3a06a58e0569
15	DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	cd10675a-62a2-4e0d-b212-7cbe34af9d37	Regular		true	Import	DateTableTemplate b50879b8 a09d 4fd7 b9a6 7a34995295aa (15)	Calendar(Date(2015,1,1), Date(2015,1,1))	false	true		c8639ee7-91c4-41ff-868a-33a2ed4c13db
888	fact_portfolio_snapshot	cd10675a-62a2-4e0d-b212-7cbe34af9d37	Regular		false	Import	fact portfolio snapshot (888)		false	false		21d61f92-199f-40bd-b6c4-95a2fb307ff4
1660	fact_fees	cd10675a-62a2-4e0d-b212-7cbe34af9d37	Regular		false	Import	fact fees (1660)		false	false		80af5c69-00b1-48f2-95d1-5a0f6fb2a5c5
2230	dim_advisor	cd10675a-62a2-4e0d-b212-7cbe34af9d37	Regular		false	Import	dim advisor (2230)		false	false		d181ad82-fcea-46aa-9e35-bdfaa98f32ab
2501	dim_benchmark	cd10675a-62a2-4e0d-b212-7cbe34af9d37	Regular		false	Import	dim benchmark (2501)		false	false		3d760a83-cac5-4bde-8859-a636472f24c9
2656	dim_client	cd10675a-62a2-4e0d-b212-7cbe34af9d37	Regular		false	Import	dim client (2656)		false	false		f60500f1-f0a9-4e92-88fe-5cb6c4735bba
2659	LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	cd10675a-62a2-4e0d-b212-7cbe34af9d37	Regular		true	Import	LocalDateTable 976ce71a eea0 49bb b089 dd421adaa4b8 (2659)	Calendar(Date(Year(MIN('dim_client'[client_since])), 1, 1), Date(Year(MAX('dim_client'[client_since])), 12, 31))	true	false		17822824-2438-4b56-be02-d1912b602671
3492	dim_date	cd10675a-62a2-4e0d-b212-7cbe34af9d37	Regular		false	Import	dim date (3492)		false	false		f29230fd-5a2e-4a63-9e17-0ae7d57386ff
3495	LocalDateTable_30b0d5f8-768e-4d2a-9562-888fa2f9b2e7	cd10675a-62a2-4e0d-b212-7cbe34af9d37	Regular		true	Import	LocalDateTable 30b0d5f8 768e 4d2a 9562 888fa2f9b2e7 (3495)	Calendar(Date(Year(MIN('dim_date'[date])), 1, 1), Date(Year(MAX('dim_date'[date])), 12, 31))	true	false		a73bb761-9324-4b2b-9fd9-d9bf3066ab2d
4194	dim_security	cd10675a-62a2-4e0d-b212-7cbe34af9d37	Regular		false	Import	dim security (4194)		false	false		e7fbf2fc-bc20-445d-b8e4-925fac11625f
4782	_Measures	cd10675a-62a2-4e0d-b212-7cbe34af9d37	Regular		false	Import	 Measures (4782)		false	false		67b4b9c7-3c74-4814-a646-5fb572fadd1c

## 2. Columns
```DAX
EVALUATE
SELECTCOLUMNS (
    INFO.VIEW.COLUMNS (),
    "Table", [Table], "Column", [Name], "DataType", [DataType], "IsHidden", [IsHidden]
)
```
[Table]	[Column]	[DataType]	[IsHidden]
fact_transactions	RowNumber-2662979B-1795-4F74-8F37-6A1BA8059B61	Integer	true
fact_transactions	txn_id	Integer	false
fact_transactions	client_id	Integer	false
fact_transactions	advisor_id	Integer	false
fact_transactions	security_id	Integer	false
fact_transactions	txn_date	Date	false
fact_transactions	txn_type	Text	false
fact_transactions	shares	Number	false
fact_transactions	price	Number	false
fact_transactions	amount	Number	false
fact_transactions	is_post_departure_txn	Integer	false
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	RowNumber-2662979B-1795-4F74-8F37-6A1BA8059B61	Integer	true
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	Date	Date	true
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	Year	Integer	true
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	MonthNo	Integer	true
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	Month	Text	true
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	QuarterNo	Integer	true
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	Quarter	Text	true
DateTableTemplate_b50879b8-a09d-4fd7-b9a6-7a34995295aa	Day	Integer	true
fact_portfolio_snapshot	RowNumber-2662979B-1795-4F74-8F37-6A1BA8059B61	Integer	true
fact_portfolio_snapshot	snapshot_id	Integer	false
fact_portfolio_snapshot	client_id	Integer	false
fact_portfolio_snapshot	advisor_id	Integer	false
fact_portfolio_snapshot	benchmark_id	Integer	false
fact_portfolio_snapshot	snapshot_date	Date	false
fact_portfolio_snapshot	Year	Integer	false
fact_portfolio_snapshot	Month	Integer	false
fact_portfolio_snapshot	aum	Number	false
fact_portfolio_snapshot	return_ytd	Number	false
fact_portfolio_snapshot	benchmark_return_ytd	Number	false
fact_portfolio_snapshot	active_alpha_ytd	Number	false
fact_portfolio_snapshot	cash_pct	Number	false
fact_portfolio_snapshot	account_type	Text	false
fact_portfolio_snapshot	is_return_suspect	Integer	false
fact_fees	RowNumber-2662979B-1795-4F74-8F37-6A1BA8059B61	Integer	true
fact_fees	fee_id	Integer	false
fact_fees	client_id	Integer	false
fact_fees	advisor_id	Integer	false
fact_fees	fee_date	Date	false
fact_fees	fee_type	Text	false
fact_fees	aum_basis	Number	false
fact_fees	bps_charged	Number	false
fact_fees	amount	Number	false
dim_advisor	RowNumber-2662979B-1795-4F74-8F37-6A1BA8059B61	Integer	true
dim_advisor	advisor_id	Integer	false
dim_advisor	first_name	Text	false
dim_advisor	last_name	Text	false
dim_advisor	region	Text	false
dim_advisor	years_experience	Integer	false
dim_advisor	aum_target_mm	Integer	false
dim_advisor	certifications	Text	false
dim_benchmark	RowNumber-2662979B-1795-4F74-8F37-6A1BA8059B61	Integer	true
dim_benchmark	benchmark_id	Integer	false
dim_benchmark	name	Text	false
dim_benchmark	asset_class	Text	false
dim_benchmark	ticker_proxy	Text	false
dim_client	RowNumber-2662979B-1795-4F74-8F37-6A1BA8059B61	Integer	true
dim_client	client_id	Integer	false
dim_client	first_name	Text	false
dim_client	last_name	Text	false
dim_client	age	Integer	false
dim_client	city	Text	false
dim_client	state	Text	false
dim_client	zip_code	Text	false
dim_client	risk_profile	Text	false
dim_client	client_tier	Text	false
dim_client	primary_account_type	Text	false
dim_client	initial_aum	Number	false
dim_client	client_since	Date	false
dim_client	advisor_id	Integer	false
dim_client	is_active	True/False	false
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	RowNumber-2662979B-1795-4F74-8F37-6A1BA8059B61	Integer	true
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	Date	Date	true
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	Year	Integer	true
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	MonthNo	Integer	true
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	Month	Text	true
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	QuarterNo	Integer	true
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	Quarter	Text	true
LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	Day	Integer	true
dim_date	RowNumber-2662979B-1795-4F74-8F37-6A1BA8059B61	Integer	true
dim_date	date_id	Integer	false
dim_date	Date	Date	false
dim_date	Year	Integer	false
dim_date	Quarter	Integer	false
dim_date	Month	Integer	false
dim_date	month_name	Text	false
dim_date	week_of_year	Integer	false
dim_date	day_of_week	Text	false
dim_date	is_month_end	Integer	false
dim_date	is_quarter_end	Integer	false
dim_date	is_year_end	Integer	false
dim_date	is_trading_day	Integer	false
LocalDateTable_30b0d5f8-768e-4d2a-9562-888fa2f9b2e7	RowNumber-2662979B-1795-4F74-8F37-6A1BA8059B61	Integer	true
LocalDateTable_30b0d5f8-768e-4d2a-9562-888fa2f9b2e7	Date	Date	true
LocalDateTable_30b0d5f8-768e-4d2a-9562-888fa2f9b2e7	Year	Integer	true
LocalDateTable_30b0d5f8-768e-4d2a-9562-888fa2f9b2e7	MonthNo	Integer	true
LocalDateTable_30b0d5f8-768e-4d2a-9562-888fa2f9b2e7	Month	Text	true
LocalDateTable_30b0d5f8-768e-4d2a-9562-888fa2f9b2e7	QuarterNo	Integer	true
LocalDateTable_30b0d5f8-768e-4d2a-9562-888fa2f9b2e7	Quarter	Text	true
LocalDateTable_30b0d5f8-768e-4d2a-9562-888fa2f9b2e7	Day	Integer	true
dim_security	RowNumber-2662979B-1795-4F74-8F37-6A1BA8059B61	Integer	true
dim_security	security_id	Integer	false
dim_security	ticker	Text	false
dim_security	name	Text	false
dim_security	asset_class	Text	false
dim_security	sector	Text	false
dim_security	benchmark_id	Integer	false
dim_security	is_etf	True/False	false
dim_security	expense_ratio_bps	Integer	false
_Measures	RowNumber-2662979B-1795-4F74-8F37-6A1BA8059B61	Integer	true

## 3. Relationships
```DAX
EVALUATE INFO.VIEW.RELATIONSHIPS ()
```
> [ID]	[Name]	[Relationship]	[Model]	[IsActive]	[CrossFilteringBehavior]	[RelyOnReferentialIntegrity]	[FromTable]	[FromColumn]	[FromCardinality]	[ToTable]	[ToColumn]	[ToCardinality]	[State]	[SecurityFilteringBehavior]
2450	AutoDetected_47d2c78f-3915-4351-b30d-fc5f654a65f4	'fact_transactions'[advisor_id] *[<-]1 'dim_advisor'[advisor_id]	cd10675a-62a2-4e0d-b212-7cbe34af9d37	true	OneDirection	false	fact_transactions	advisor_id	Many	dim_advisor	advisor_id	One	Ready	Single
3424	AutoDetected_080dc0c9-a847-4102-8fe6-5527ad4e80b2	'fact_transactions'[client_id] *[<-]1 'dim_client'[client_id]	cd10675a-62a2-4e0d-b212-7cbe34af9d37	true	OneDirection	false	fact_transactions	client_id	Many	dim_client	client_id	One	Ready	Single
4453	AutoDetected_2f815d05-ddf4-42b9-bf11-303f56a168d6	'fact_transactions'[security_id] *[<-]1 'dim_security'[security_id]	cd10675a-62a2-4e0d-b212-7cbe34af9d37	true	OneDirection	false	fact_transactions	security_id	Many	dim_security	security_id	One	Ready	Single
4712	6deec966-5197-f019-8717-87cd3326e62d	'fact_transactions'[txn_date] *[<-]1 'dim_date'[date]	cd10675a-62a2-4e0d-b212-7cbe34af9d37	true	OneDirection	false	fact_transactions	txn_date	Many	dim_date	date	One	Ready	Single
2451	AutoDetected_515f758c-a4c4-4e3e-8414-fe1239270ac5	'fact_portfolio_snapshot'[advisor_id] *[<-]1 'dim_advisor'[advisor_id]	cd10675a-62a2-4e0d-b212-7cbe34af9d37	true	OneDirection	false	fact_portfolio_snapshot	advisor_id	Many	dim_advisor	advisor_id	One	Ready	Single
2639	AutoDetected_27290db9-48a2-4230-a18e-ac5fca16ab64	'fact_portfolio_snapshot'[benchmark_id] *[<-]1 'dim_benchmark'[benchmark_id]	cd10675a-62a2-4e0d-b212-7cbe34af9d37	true	OneDirection	false	fact_portfolio_snapshot	benchmark_id	Many	dim_benchmark	benchmark_id	One	Ready	Single
3425	AutoDetected_8da07bbb-379a-44b4-8620-2cb9df480b79	'fact_portfolio_snapshot'[client_id] *[<-]1 'dim_client'[client_id]	cd10675a-62a2-4e0d-b212-7cbe34af9d37	true	OneDirection	false	fact_portfolio_snapshot	client_id	Many	dim_client	client_id	One	Ready	Single
4695	aa81e5e4-13d7-2473-c80b-1050d4fb268e	'fact_portfolio_snapshot'[snapshot_date] *[<-]1 'dim_date'[date]	cd10675a-62a2-4e0d-b212-7cbe34af9d37	true	OneDirection	false	fact_portfolio_snapshot	snapshot_date	Many	dim_date	date	One	Ready	Single
2452	AutoDetected_13cb45f8-9f1d-42c6-9326-a4402ef86ceb	'fact_fees'[advisor_id] *[<-]1 'dim_advisor'[advisor_id]	cd10675a-62a2-4e0d-b212-7cbe34af9d37	true	OneDirection	false	fact_fees	advisor_id	Many	dim_advisor	advisor_id	One	Ready	Single
3426	AutoDetected_6b7ee019-ebcc-4ab0-a5f6-23016186f549	'fact_fees'[client_id] *[<-]1 'dim_client'[client_id]	cd10675a-62a2-4e0d-b212-7cbe34af9d37	true	OneDirection	false	fact_fees	client_id	Many	dim_client	client_id	One	Ready	Single
4678	fbd94a81-c893-0c31-c79a-9a0f84f664a0	'fact_fees'[fee_date] *[<-]1 'dim_date'[date]	cd10675a-62a2-4e0d-b212-7cbe34af9d37	true	OneDirection	false	fact_fees	fee_date	Many	dim_date	date	One	Ready	Single
2662	371030ed-f05a-47f6-a233-06998810b983	'dim_client'[client_since] *[<-]1 'LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8'[Date]	cd10675a-62a2-4e0d-b212-7cbe34af9d37	true	OneDirection	false	dim_client	client_since	Many	LocalDateTable_976ce71a-eea0-49bb-b089-dd421adaa4b8	date	One	Ready	Single
3498	4ef23535-e977-479b-98bc-f80d9c25c9a5	'dim_date'[date] *[<-]1 'LocalDateTable_30b0d5f8-768e-4d2a-9562-888fa2f9b2e7'[Date]	cd10675a-62a2-4e0d-b212-7cbe34af9d37	true	OneDirection	false	dim_date	date	Many	LocalDateTable_30b0d5f8-768e-4d2a-9562-888fa2f9b2e7	date	One	Ready	Single
4454	AutoDetected_031cb484-3962-4004-9c23-08d705a8563e	'dim_security'[benchmark_id] *[<-]1 'dim_benchmark'[benchmark_id]	cd10675a-62a2-4e0d-b212-7cbe34af9d37	true	OneDirection	false	dim_security	benchmark_id	Many	dim_benchmark	benchmark_id	One	Ready	Single

*(Optional, for documentation: `EVALUATE INFO.VIEW.MEASURES ()` lists every measure in `_Measures` with its DAX.)*
