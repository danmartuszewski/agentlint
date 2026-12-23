export const dailySales = `
  SELECT local_date, SUM(net_amount) AS total
  FROM sales_daily
  WHERE season_id = $1
  GROUP BY local_date
  ORDER BY local_date
`;
